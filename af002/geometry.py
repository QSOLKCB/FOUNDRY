# SPDX-License-Identifier: Apache-2.0
"""Bounded binary64 geometry kernels. No renderer or approximate NN queries."""
import numpy as np
from numba import njit

AREA_EPS = 1e-15  # square metres in common comparison frame
MAX_QUERY_WORK = 100_000_000
MAX_RASTER_WORK = 100_000_000


@njit(cache=True)
def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


@njit(cache=True)
def closest(p, t):
    # Ericson's Voronoi-region method; valid only for positive-area triangles.
    a, b, c = t[0], t[1], t[2]
    ab, ac, ap = b-a, c-a, p-a
    d1, d2 = dot(ab, ap), dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        return a, np.array([1., 0., 0.])
    bp = p-b
    d3, d4 = dot(ab, bp), dot(ac, bp)
    if d3 >= 0 and d4 <= d3:
        return b, np.array([0., 1., 0.])
    vc = d1*d4-d3*d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1/(d1-d3)
        return a+v*ab, np.array([1-v, v, 0.])
    cp = p-c
    d5, d6 = dot(ab, cp), dot(ac, cp)
    if d6 >= 0 and d5 <= d6:
        return c, np.array([0., 0., 1.])
    vb = d5*d2-d1*d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2/(d2-d6)
        return a+w*ac, np.array([1-w, 0., w])
    va = d3*d6-d5*d4
    if va <= 0 and d4-d3 >= 0 and d5-d6 >= 0:
        w = (d4-d3)/((d4-d3)+(d5-d6))
        return b+w*(c-b), np.array([0., 1-w, w])
    denom = va+vb+vc
    if denom <= 0:  # ill-conditioned triangle: fail rather than invent a distance
        raise ValueError("ill-conditioned closest-triangle query")
    v, w = vb/denom, vc/denom
    return a+ab*v+ac*w, np.array([1-v-w, v, w])


class BVH:
    """Stable median split on largest centroid extent, at most eight faces/leaf."""
    def __init__(self, triangles, valid):
        self.triangles = triangles
        self.order = np.flatnonzero(valid).astype(np.int64)
        if not len(self.order):
            raise ValueError("no positive-area surface")
        lower, upper = triangles.min(axis=1), triangles.max(axis=1)
        centers = (lower+upper)*.5
        bounds, links = [], []

        def build(start, end):
            ids = self.order[start:end]
            node = len(bounds)
            bounds.append([lower[ids].min(axis=0), upper[ids].max(axis=0)])
            links.append([-1, -1, start, end])
            if end-start > 8:
                axis = int(np.argmax(np.ptp(centers[ids], axis=0)))
                # Stable tie ordering; no platform-dependent partition order.
                self.order[start:end] = ids[np.argsort(centers[ids, axis], kind="stable")]
                mid = (start+end)//2
                links[node][:2] = build(start, mid), build(mid, end)
            return node

        build(0, len(self.order))
        self.bounds = np.asarray(bounds, dtype=np.float64)
        self.links = np.asarray(links, dtype=np.int64)

    def query(self, points):
        return query(points, self.triangles, self.order, self.bounds, self.links)


@njit(cache=True)
def box_distance(p, box):
    v = 0.
    for k in range(3):
        d = max(box[0,k]-p[k], p[k]-box[1,k], 0.)
        v += d*d
    return v


@njit(cache=True)
def query(points, triangles, order, bounds, links):
    n = len(points)
    distance = np.empty(n)
    face = np.empty(n, np.int64)
    bary = np.empty((n, 3))
    stack = np.empty(64, np.int64)
    work = 0
    for i in range(n):
        p = points[i]
        best, best_id = np.inf, -1
        top = 1
        stack[0] = 0
        while top:
            work += 1
            if work > MAX_QUERY_WORK:
                raise ValueError("nearest-surface work budget exceeded")
            top -= 1
            node = stack[top]
            # Guard roundoff in AABB pruning; do not prune equal distances.
            if box_distance(p, bounds[node]) > best + 1e-14*max(best, 1e-20):
                continue
            left, right, start, end = links[node]
            if left < 0:
                for j in range(start, end):
                    work += 1
                    if work > MAX_QUERY_WORK:
                        raise ValueError("nearest-surface work budget exceeded")
                    f = order[j]
                    q, w = closest(p, triangles[f])
                    d = dot(p-q, p-q)
                    if d < best or (d == best and (best_id < 0 or f < best_id)):
                        best, best_id = d, f
                        bary[i] = w
            else:
                if box_distance(p, bounds[left]) > box_distance(p, bounds[right]):
                    left, right = right, left
                if top+2 > len(stack):
                    raise ValueError("BVH depth budget exceeded")
                stack[top], stack[top+1] = right, left
                top += 2
        if best_id < 0 or not np.isfinite(best):
            raise ValueError("nearest-surface query failed")
        distance[i], face[i] = np.sqrt(best), best_id
    return distance, face, bary, work


def surface(triangles):
    cross = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
    area = np.linalg.norm(cross, axis=1)*.5
    valid = area > AREA_EPS
    normal = np.zeros_like(cross)
    normal[valid] = cross[valid]/(2*area[valid,None])
    if not valid.any():
        raise ValueError("no positive-area surface")
    return area, normal, valid


def sample(triangles, area, valid, count, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    weights = np.where(valid, area, 0.)
    cdf = np.cumsum(weights)
    ids = np.searchsorted(cdf, np.minimum(rng.random(count)*cdf[-1], np.nextafter(cdf[-1],0)), side="right")
    u, v = rng.random((2, count))
    s = np.sqrt(u)
    bary = np.column_stack((1-s, s*(1-v), s*v))
    return np.einsum("ij,ijk->ik", bary, triangles[ids]), ids, bary


def stats(values):
    values = np.asarray(values, dtype=np.float64)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("empty or nonfinite measurement")
    return dict(mean=float(values.mean()), median=float(np.median(values)),
                rms=float(np.sqrt(np.mean(values**2))), p95=float(np.percentile(values,95)),
                p99=float(np.percentile(values,99)), maximum=float(values.max()))


@njit(cache=True)
def raster(projected, valid, size):
    mask = np.zeros((size,size), np.bool_)
    work = 0
    for i in range(len(projected)):
        if not valid[i]:
            continue
        a,b,c = projected[i]
        x0=max(0,int(np.ceil(min(a[0],b[0],c[0])-.5)))
        x1=min(size-1,int(np.floor(max(a[0],b[0],c[0])-.5)))
        y0=max(0,int(np.ceil(min(a[1],b[1],c[1])-.5)))
        y1=min(size-1,int(np.floor(max(a[1],b[1],c[1])-.5)))
        if x1<x0 or y1<y0:
            continue
        work += (x1-x0+1)*(y1-y0+1)
        if work>MAX_RASTER_WORK:
            raise ValueError("silhouette raster work budget exceeded")
        sign=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(sign)<1e-12:
            continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px,py=x+.5,y+.5
                e1=(b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0])
                e2=(c[0]-b[0])*(py-b[1])-(c[1]-b[1])*(px-b[0])
                e3=(a[0]-c[0])*(py-c[1])-(a[1]-c[1])*(px-c[0])
                if (e1>=0 and e2>=0 and e3>=0) or (e1<=0 and e2<=0 and e3<=0):
                    mask[y,x]=True
    return mask


def silhouettes(a,b,va,vb,views,size,observe=None):
    rows=[]
    for yaw,elevation in views:
        az,el=np.radians([yaw,elevation])
        right=np.array([np.cos(az),0.,-np.sin(az)])
        up=np.array([-np.sin(az)*np.sin(el),np.cos(el),-np.cos(az)*np.sin(el)])
        basis=np.column_stack((right,up))
        pa,pb=a@basis,b@basis
        lo=np.minimum(pa.min(axis=(0,1)),pb.min(axis=(0,1)))
        hi=np.maximum(pa.max(axis=(0,1)),pb.max(axis=(0,1)))
        span=float(max(hi-lo))
        if span<=0:
            raise ValueError("degenerate silhouette frame")
        center=(lo+hi)/2
        ma=raster((pa-center)*(size-4)/span+size/2,va,size)
        mb=raster((pb-center)*(size-4)/span+size/2,vb,size)
        if observe is not None:
            observe(ma,mb)
        union=int(np.count_nonzero(ma|mb))
        rows.append(dict(yaw=yaw,elevation=elevation,union=union,
                         intersection=int(np.count_nonzero(ma&mb)),
                         iou=float(np.count_nonzero(ma&mb)/union) if union else None))
    return rows

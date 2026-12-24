// decim <in> <out> n1 n2 n3 : quadric edge collapse keeping colours, normals and open edges; one pass, three levels.
// in: u32 nv, nt; f32 pos[3nv], nrm[3nv], col[3nv] (0..1); u32 grp[nv]; u32 idx[3nt]. out: per level u32 nv, nt, then the same arrays
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <algorithm>
#include <cstdint>
using namespace std; typedef double D;
struct V3 { D x, y, z; V3 operator+(V3 o) const { return { x + o.x, y + o.y, z + o.z }; } V3 operator-(V3 o) const { return { x - o.x, y - o.y, z - o.z }; } V3 operator*(D s) const { return { x * s, y * s, z * s }; } };
static D dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; } static V3 cross(V3 a, V3 b) { return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; } static D len(V3 a) { return sqrt(dot(a, a)); }
struct Q { D a[10] = {}; void plane(V3 n, D d, D w) { D v[4] = { n.x, n.y, n.z, d }; int k = 0; for (int i = 0; i < 4; i++) for (int j = i; j < 4; j++) a[k++] += w * v[i] * v[j]; } void add(const Q& o) { for (int i = 0; i < 10; i++) a[i] += o.a[i]; }
	D ev(V3 p) const { return a[0] * p.x * p.x + 2 * a[1] * p.x * p.y + 2 * a[2] * p.x * p.z + 2 * a[3] * p.x + a[4] * p.y * p.y + 2 * a[5] * p.y * p.z + 2 * a[6] * p.y + a[7] * p.z * p.z + 2 * a[8] * p.z + a[9]; } };
struct E { float c; uint32_t a, b, va, vb; bool operator<(const E& o) const { return c > o.c; } };
int main(int ac, char** av)
{
	FILE* f = fopen(av[1], "rb"); uint32_t nv, nt; fread(&nv, 4, 1, f); fread(&nt, 4, 1, f); auto rd = [&](size_t n) { vector<float> r(n); fread(r.data(), 4, n, f); return r; };
	auto fp = rd(3 * nv), fn = rd(3 * nv), fc = rd(3 * nv); vector<uint32_t> grp(nv), ix(3 * (size_t)nt); fread(grp.data(), 4, nv, f); fread(ix.data(), 4, ix.size(), f); fclose(f);
	vector<V3> P(nv), N(nv), C(nv); for (uint32_t i = 0; i < nv; i++) { P[i] = { fp[3 * i], fp[3 * i + 1], fp[3 * i + 2] }; N[i] = { fn[3 * i], fn[3 * i + 1], fn[3 * i + 2] }; C[i] = { fc[3 * i], fc[3 * i + 1], fc[3 * i + 2] }; }
	vector<Q> q(nv); vector<vector<uint32_t>> vf(nv); vector<char> dead(nt, 0), gone(nv, 0); vector<uint32_t> ver(nv, 0); size_t live = 0;
	for (uint32_t t = 0; t < nt; t++) { uint32_t* i = &ix[3 * t]; if (i[0] == i[1] || i[1] == i[2] || i[0] == i[2]) { dead[t] = 1; continue; } V3 n = cross(P[i[1]] - P[i[0]], P[i[2]] - P[i[0]]); D l = len(n); live++; for (int k = 0; k < 3; k++) vf[i[k]].push_back(t); if (l < 1e-12) continue; n = n * (1 / l); D d = -dot(n, P[i[0]]); for (int k = 0; k < 3; k++) q[i[k]].plane(n, d, l * .5 + 1e-4); }
	vector<char> bnd(nv, 0);
	auto shared = [&](uint32_t a, uint32_t b) { int c = 0; for (uint32_t t : vf[a]) if (!dead[t]) { uint32_t* i = &ix[3 * t]; if (i[0] == b || i[1] == b || i[2] == b) c++; } return c; };
	for (uint32_t t = 0; t < nt; t++) if (!dead[t]) for (int k = 0; k < 3; k++) { uint32_t a = ix[3 * t + k], b = ix[3 * t + (k + 1) % 3]; if (shared(a, b) == 1) { bnd[a] = bnd[b] = 1; V3 n = cross(P[ix[3 * t + 1]] - P[ix[3 * t]], P[ix[3 * t + 2]] - P[ix[3 * t]]), e = P[b] - P[a], m = cross(e, n); D l = len(m); if (l > 1e-12) { m = m * (1 / l); D w = dot(e, e) * 3; q[a].plane(m, -dot(m, P[a]), w); q[b].plane(m, -dot(m, P[a]), w); } } }
	auto best = [&](uint32_t a, uint32_t b, V3& bp, D& bt) {
		Q s = q[a]; s.add(q[b]); V3 e = P[b] - P[a]; D L2 = dot(e, e), bc = 1e300; auto tr = [&](V3 p, D t) { D c = fabs(s.ev(p)); if (c < bc) { bc = c; bp = p; bt = t; } };
		if (bnd[a] != bnd[b]) { if (bnd[a]) tr(P[a], 0); else tr(P[b], 1); } else { tr((P[a] + P[b]) * .5, .5); tr(P[a], 0); tr(P[b], 1); D* m = s.a; D A = m[0], B = m[1], CC = m[2], Dd = m[4], Ee = m[5], F = m[7]; D det = A * (Dd * F - Ee * Ee) - B * (B * F - Ee * CC) + CC * (B * Ee - Dd * CC); D sc = A + Dd + F;
			if (det > 1e-4 * sc * sc * sc) { V3 r = { -m[3], -m[6], -m[8] }; V3 p; p.x = (r.x * (Dd * F - Ee * Ee) - B * (r.y * F - Ee * r.z) + CC * (r.y * Ee - Dd * r.z)) / det; p.y = (A * (r.y * F - Ee * r.z) - r.x * (B * F - Ee * CC) + CC * (B * r.z - r.y * CC)) / det; p.z = (A * (Dd * r.z - r.y * Ee) - B * (B * r.z - r.y * CC) + r.x * (B * Ee - Dd * CC)) / det; V3 mid = (P[a] + P[b]) * .5; if (dot(p - mid, p - mid) < L2) { D t = min(1., max(0., dot(p - P[a], e) / (L2 + 1e-20))); tr(p, t); } } }
		V3 dc = C[a] - C[b]; D dn = 1 - dot(N[a], N[b]); return bc + L2 * (.18 * dot(dc, dc) * sqrt(L2) + .004 * dn + 1e-5); };
	priority_queue<E> h; auto push = [&](uint32_t a, uint32_t b) { V3 p; D t; D c = best(a, b, p, t); h.push({ (float)c, a, b, ver[a], ver[b] }); };
	for (uint32_t t = 0; t < nt; t++) if (!dead[t]) for (int k = 0; k < 3; k++) { uint32_t a = ix[3 * t + k], b = ix[3 * t + (k + 1) % 3]; if (a < b || shared(a, b) == 1) push(a, b); }
	FILE* o = fopen(av[2], "wb"); vector<uint32_t> nb, nb2;
	for (int lv = 3; lv < ac; lv++) {
		size_t target = (size_t)atoll(av[lv]);
		while (live > target && !h.empty()) {
			E e = h.top(); h.pop(); uint32_t a = e.a, b = e.b; if (gone[a] || gone[b] || ver[a] != e.va || ver[b] != e.vb) continue; V3 p; D t; best(a, b, p, t); int sh = shared(a, b); if (!sh) continue;
			auto ring = [&](uint32_t v, vector<uint32_t>& r) { r.clear(); for (uint32_t x : vf[v]) if (!dead[x]) for (int k = 0; k < 3; k++) if (ix[3 * x + k] != v) r.push_back(ix[3 * x + k]); sort(r.begin(), r.end()); r.erase(unique(r.begin(), r.end()), r.end()); };
			ring(a, nb); ring(b, nb2); int cm = 0; for (size_t i = 0, j = 0; i < nb.size() && j < nb2.size();) { if (nb[i] == nb2[j]) { cm++; i++; j++; } else if (nb[i] < nb2[j]) i++; else j++; } if (cm != sh) continue;
			if (nb.size() <= 3 && nb2.size() <= 3 && !bnd[a] && !bnd[b]) { continue; }
			bool bad = false; for (int s = 0; s < 2 && !bad; s++) { uint32_t v = s ? b : a, w = s ? a : b; for (uint32_t x : vf[v]) if (!dead[x]) { uint32_t* i = &ix[3 * x]; if (i[0] == w || i[1] == w || i[2] == w) continue; V3 T[3] = { P[i[0]], P[i[1]], P[i[2]] }; V3 n0 = cross(T[1] - T[0], T[2] - T[0]); for (int k = 0; k < 3; k++) if (i[k] == v) T[k] = p; V3 n1 = cross(T[1] - T[0], T[2] - T[0]); D l0 = len(n0), l1 = len(n1); if (l0 > 1e-10 && (l1 < 1e-9 || dot(n0, n1) < .25 * l0 * l1)) { bad = true; break; } } }
			if (bad) continue;
			P[a] = p; V3 n = N[a] * (1 - t) + N[b] * t; D l = len(n); if (l > 1e-6) N[a] = n * (1 / l); C[a] = C[a] * (1 - t) + C[b] * t; q[a].add(q[b]); bnd[a] |= bnd[b]; gone[b] = 1; ver[a]++;
			for (uint32_t x : vf[b]) if (!dead[x]) { uint32_t* i = &ix[3 * x]; if (i[0] == a || i[1] == a || i[2] == a) { dead[x] = 1; live--; } else { for (int k = 0; k < 3; k++) if (i[k] == b) i[k] = a; vf[a].push_back(x); } }
			vf[b].clear(); auto& L = vf[a]; L.erase(remove_if(L.begin(), L.end(), [&](uint32_t x) { return dead[x]; }), L.end()); ring(a, nb); vector<uint32_t> r = nb; for (uint32_t v : r) push(a, v);
		}
		vector<uint32_t> mp(nv, ~0u), I; vector<float> op, on, oc; vector<uint32_t> og; uint32_t m = 0;
		for (uint32_t t = 0; t < nt; t++) if (!dead[t]) for (int k = 0; k < 3; k++) { uint32_t v = ix[3 * t + k]; if (mp[v] == ~0u) { mp[v] = m++; for (D z : { P[v].x, P[v].y, P[v].z }) op.push_back((float)z); for (D z : { N[v].x, N[v].y, N[v].z }) on.push_back((float)z); for (D z : { C[v].x, C[v].y, C[v].z }) oc.push_back((float)z); og.push_back(grp[v]); } I.push_back(mp[v]); }
		uint32_t t = (uint32_t)I.size() / 3; fwrite(&m, 4, 1, o); fwrite(&t, 4, 1, o); fwrite(op.data(), 4, op.size(), o); fwrite(on.data(), 4, on.size(), o); fwrite(oc.data(), 4, oc.size(), o); fwrite(og.data(), 4, og.size(), o); fwrite(I.data(), 4, I.size(), o);
	}
	fclose(o); return 0;
}

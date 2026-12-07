"""Held-out (x, LP activity, sinkhorn-best surrogate activity) for the 129-country pool of run 20260710_sinkhorn_sweep."""
import sys, json, hashlib, numpy as np
sys.path.insert(0, '.')
from sklearn.model_selection import train_test_split
from proto_iam_acceleration.lp_surrogate.sampling.ensemble import generate_ensemble_dual_dataset
from proto_iam_acceleration.lp_surrogate.sampling.core import SAMPLER_VERSION
from proto_iam_acceleration.lp_surrogate.scenarios.vocabulary import GLOBAL_TECHS
from proto_iam_acceleration.lp_surrogate.architectures.sigmoid import load_surrogate_sig, predict_sig
from proto_iam_acceleration.lp_surrogate.architectures.baseline_mlp import log1p_features
iso3s = open('iso129.txt').read().split(',')
print(len(iso3s), 'pool hash', hashlib.sha256(",".join(sorted(iso3s)).encode()).hexdigest()[:12], '(expect 8183292269eb)')
fp = hashlib.sha256(json.dumps({"iso3s": sorted(iso3s), "n_per_tech": 100, "seed": 0, "sampler_version": SAMPLER_VERSION}, sort_keys=True).encode()).hexdigest()[:12]
print('dataset fingerprint (guess at train script formula)', fp, '(expect 05240efd0f55)')
X, Y_act, Y_dual, cidx, _, fails = generate_ensemble_dual_dataset(iso3s=iso3s, n_per_tech=100, seed=0)
iso = np.array(iso3s)[cidx]
_, te = train_test_split(np.arange(len(X)), test_size=0.1, stratify=iso, random_state=0)
path = '/mnt/user-data/uploads/proto-iam-acceleration/models/ensemble/runs/20260710_unknown_sinkhorn_sweep/sigmoid_price_sinkhorn_best.pt'
model, x_scaler, n_tech, device, log_transform = load_surrogate_sig(path)
x = X[te]; xf = log1p_features(x, n_tech) if log_transform else x
mu, _ = predict_sig(x, x_scaler.transform(xf), device, model)
np.savez_compressed('pairs_sinkhorn.npz', x=x, y_lp=Y_act[te], iso3=iso[te], techs=np.array(GLOBAL_TECHS), sinkhorn_K128_6000ep=mu)
y = Y_act[te]; dem = x[:, -1]
print(x.shape, len(fails), 'skipped'); print('R2 %.3f' % (1-((y-mu)**2).sum()/((y-y.mean(0))**2).sum()), '(run reports 0.983)')
r = (mu.sum(1) - y.sum(1)) / y.sum(1); print('balance rel err vs LP total: median %.4f p95 %.4f' % (np.median(np.abs(r)), np.percentile(np.abs(r), 95)))

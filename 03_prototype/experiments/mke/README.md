# MKE Evaluation — how to actually run it

This replaces Table 1's projected numbers with measured ones. Nothing here
has been run yet — these are the exact commands, in order, for when you're
ready. Everything below targets only your own local minikube cluster.

## 0. Install tooling (not done for you — see 06_jury_review follow-up)

```bash
brew install minikube kubectl helm colima docker
colima start --cpu 4 --memory 8 --disk 30   # put --disk on a volume with room if your main disk is tight
minikube start --driver=docker
```

Check `df -h` first — a minikube cluster + Keto + this topology needs a
few GB. If your main disk is tight, point colima/minikube's data dirs at a
roomier volume before starting them:

```bash
export MINIKUBE_HOME=/path/to/roomier/volume/.minikube
export COLIMA_HOME=/path/to/roomier/volume/.colima
```

## 1. Deploy the testbed

```bash
cd ../../mtd_controller/k8s
kubectl apply -f 00-namespace.yaml -f 01-topology.yaml -f 02-rbac.yaml

helm repo add ory https://k8s.ory.sh/helm/charts
helm repo update
helm install keto ory/keto -f 03-keto-values.yaml --set fullnameOverride=keto

kubectl get svc keto   # confirm ports 4466 (read) and 4467 (write) exist here;
                        # if not, see 04-keto-alias-svc.yaml

eval $(minikube docker-env)
docker build -t mtd-controller:local ../mtd_controller
minikube image load mtd-controller:local   # if not using the docker driver's shared daemon

kubectl apply -f 05-controller-deployment.yaml
kubectl logs -f deployment/mtd-controller   # confirm it's rotating every 60s
```

## 2. Run the experiments

```bash
pip install -r requirements.txt
python run_mke_experiments.py --reps 30 --out-dir ./results
```

This runs Experiments 1 and 2 (port_scan / service_enumeration /
exploit_attempt, each under no-MTD and MTD-active, 30 reps each — scales
`mtd-controller` to 0/1 replicas between conditions) and Experiment 3
(slow scan, MTD active only). Writes `results/mke_results.csv` and
`results/mke_results_summary.md` (replaces Table 1).

## 3. Service Disruption Rate (SDR)

Run this **concurrently**, in a separate terminal, while Experiment 1/2's
`mtd_active` condition is running (or any time MTD is active for several
minutes):

```bash
kubectl port-forward svc/keto 4466:4466 &
python legit_traffic.py --duration 300 --out-csv sdr_log.csv
```

Prints the measured SDR (target from §3.6.2: < 1%).

## 4. Clean up

```bash
minikube stop
```

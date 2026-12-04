import json
from pathlib import Path

panels = []
ds = {"type": "prometheus", "uid": "prometheus"}
job = 'job="blackbox-ministry-portal"'

def add(title, expr, kind="stat", unit="none", mappings=None):
    i = len(panels)
    field = {"unit": unit}
    if mappings:
        field["mappings"] = mappings
    panels.append({
        "id": i + 1,
        "title": title,
        "type": kind,
        "datasource": ds,
        "gridPos": {"x": 12 * (i % 2), "y": 8 * (i // 2), "w": 12, "h": 8},
        "targets": [{
            "refId": "A",
            "expr": expr,
            "datasource": ds,
            "instant": kind != "timeseries",
            "range": kind == "timeseries"
        }],
        "fieldConfig": {"defaults": field, "overrides": []},
        "options": {}
    })

for env in ("portal-lab", "gitops-lab"):
    sel = '{' + job + ',environment="' + env + '"}'
    metric = 'probe_success' + sel
    mapping = [{
        "type": "value",
        "options": {
            "0": {"text": "DOWN", "color": "red"},
            "1": {"text": "UP", "color": "green"},
            "-1": {"text": "UNKNOWN", "color": "gray"}
        }
    }]
    add(env + " status", metric + ' or (absent(' + metric + ') * -1)', mappings=mapping)
    add(env + " availability (5m)", 'avg_over_time(' + metric + '[5m])*100', "gauge", "percent")

add("Probe duration", 'probe_duration_seconds{' + job + '}*1000', "timeseries", "ms")
add("HTTP status", 'probe_http_status_code{' + job + '}')

dashboard = {
    "title": "Ministry Portal - Blackbox Monitoring",
    "uid": "ministry-portal-blackbox",
    "schemaVersion": 39,
    "refresh": "30s",
    "panels": panels
}

Path("ministry-portal.json").write_text(json.dumps(dashboard, indent=2))
print("Dashboard généré avec succès : ministry-portal.json")
k = '{deployment="ministry-portal",namespace=~"portal-lab|gitops-lab"}'
a = 'kube_deployment_status_replicas_available'+k
d = 'kube_deployment_spec_replicas'+k
add("Desired replicas",d)
add("Available replicas",a)
add("Replica readiness",'100*'+a+' / on(namespace,deployment) ('+d+' > 0)',"gauge","percent")
c = '{namespace=~"portal-lab|gitops-lab",pod=~"ministry-portal-.*",container!="",container!="POD"}'
add("CPU (mCPU)",'sum by(namespace)(rate(container_cpu_usage_seconds_total'+c+'[5m]))*1000',"timeseries")
add("Memory (MiB)",'sum by(namespace)(container_memory_working_set_bytes'+c+')/1024/1024',"timeseries")
add("Scrape health","up","table")
for panel in panels:
    if panel['type']=='gauge':
        panel['fieldConfig']['defaults'].update({"min":0,"max":100})
        panel['fieldConfig']['defaults']['thresholds']={"mode":"absolute","steps":[{"color":"red","value":None},{"color":"orange","value":95},{"color":"green","value":99.9}]}
obj={"uid":"ministry-portal-operations","title":"Ministry Portal - Operations Dashboard","schemaVersion":39,"version":1,"refresh":"30s","time":{"from":"now-15m","to":"now"},"panels":panels}
Path('ministry-portal-operations.json').write_text(json.dumps(obj,indent=2))
print(len(panels),"panels")

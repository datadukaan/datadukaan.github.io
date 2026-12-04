"""Read real stage metrics (shuffle bytes, spill, task counts) from Spark's local status API."""
import json, urllib.request

def _get(s, path):
    url = s.sparkContext.uiWebUrl + "/api/v1/applications/" + s.sparkContext.applicationId + path
    return json.load(urllib.request.urlopen(url))

def stage_metrics(s, group):
    """Sum metrics over all stages of the jobs run under job group `group`."""
    st = s.sparkContext.statusTracker()
    sids = {sid for j in st.getJobIdsForGroup(group) for sid in st.getJobInfo(j).stageIds}
    out = dict(shuffle_records=0, shuffle_write=0, spill_mem=0, spill_disk=0, tasks=[])
    for sid in sorted(sids):
        for a in _get(s, f"/stages/{sid}"):
            if a.get("status") != "COMPLETE": continue
            out["shuffle_write"] += a["shuffleWriteBytes"]; out["shuffle_records"] += a["shuffleWriteRecords"]
            out["spill_mem"] += a["memoryBytesSpilled"]; out["spill_disk"] += a["diskBytesSpilled"]
            out["tasks"].append(a["numTasks"])
    return out

def mb(b): return f"{b / 1e6:,.1f} MB" if b >= 1e5 else f"{b / 1e3:,.1f} KB"

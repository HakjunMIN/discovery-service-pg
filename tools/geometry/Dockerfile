# Built by tools/geometry/build.sh from a staged context (runner + geometry.py + presets).
FROM acrdiscovery462649swc.azurecr.io/postech-materials-md@sha256:3ba2a53b3c56fa021a16c427e860c1fcbaeb76b88ed8b1b052a7d873660f2d66
COPY run_geometry.py geometry.py /opt/geometry/
COPY presets/ /opt/geometry/presets/
RUN python3 /opt/geometry/run_geometry.py custom /tmp/selftest \
      '{"format_version":1,"seed":1,"time_budget_seconds":5,"claims":{"dt_ratio_max":2.0,"greedy_ratio_max":2.0},"families":[{"name":"pushed","sizes":[8],"trials":1,"radius":1000000000,"push":0.0001}]}' \
    && rm -rf /tmp/selftest

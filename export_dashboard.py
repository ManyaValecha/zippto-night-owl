"""Export a self-contained dashboard from the aggregate outputs."""
from pathlib import Path
root=Path(__file__).resolve().parent
html=(root/'dashboard_template.html').read_text()
for marker,name in [('__DATA__','daily.json'),('__EXPERIMENT__','experiment.json'),
                    ('__EFFECTS__','experiment_contribution.json')]:
    html=html.replace(marker,(root/name).read_text())
(root/'dashboard.html').write_text(html)

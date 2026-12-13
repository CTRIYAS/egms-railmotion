"""Build the Space's report.html from reports/RailMotion_v1_report.md (needs pandoc).

Usage: python scripts/build_space_report.py reports/RailMotion_v1_report.md report.html
"""
import re
import subprocess
import sys

GH = "https://github.com/CTRIYAS/egms-railmotion"
STYLE = ("<style>body{font-family:system-ui,sans-serif;max-width:800px;margin:2rem auto;padding:0 1rem;"
         "line-height:1.5;color:#1f2328}table{border-collapse:collapse}td,th{border:1px solid #d0d7de;"
         "padding:2px 8px}h2{border-bottom:1px solid #d0d7de}.tablewrap{overflow-x:auto;max-width:100%}</style>")

src, out = sys.argv[1], sys.argv[2]
s = subprocess.run(["pandoc", src, "-s", "--metadata", "pagetitle=RailMotion v1.0.1 report"],
                   check=True, capture_output=True, text=True).stdout
s = re.sub(r"<style>.*?</style>", STYLE, s, flags=re.S)
s = s.replace('<html xmlns="http://www.w3.org/1999/xhtml" lang="" xml:lang="">', '<html lang="en">')
s = re.sub(r'  <meta name="(generator|dcterms\.date)"[^>]*>\n', "", s)
s = re.sub(r'<tr class="(odd|even|header)">', "<tr>", s)
s = s.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
s = s.replace("</header>", f'</header>\n<p><a href="index.html">← Results page</a> · '
              f'<a href="{GH}/blob/main/reports/RailMotion_v1_report.pdf">PDF</a> · <a href="{GH}">GitHub</a></p>', 1)
s = s.replace("github.com/CTRIYAS/egms-railmotion (v1.0.1)", f'<a href="{GH}">github.com/CTRIYAS/egms-railmotion</a> (v1.0.1)')
s = s.replace("huggingface.co/spaces/Riyasct/railmotion.", '<a href="index.html">huggingface.co/spaces/Riyasct/railmotion</a>.')
# External links open in a new tab: GitHub refuses to load inside the Hugging Face frame.
s = s.replace('<a href="https://', '<a target="_blank" rel="noopener noreferrer" href="https://')
open(out, "w").write(s)

"""Minimal client for the public RKI SurvStat SOAP service (tools.rki.de/SurvStat).
python3 -I survstat.py hier                 list hierarchies
python3 -I survstat.py members <hier-id>    list members of a hierarchy
python3 -I survstat.py fetch <disease> <out.csv> [y0 y1]   weekly counts by state, e.g. Salmonellose"""
import sys, re, csv, urllib.request, urllib.error, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
URL = "https://tools.rki.de/SurvStat/SurvStatWebService.svc"
NS = 'xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:w="http://www.w3.org/2005/08/addressing" xmlns:r="http://tools.rki.de/SurvStat/" ' \
     'xmlns:m="http://schemas.datacontract.org/2004/07/Rki.SurvStat.WebService.Contracts.Mdx" ' \
     'xmlns:a="http://schemas.microsoft.com/2003/10/Serialization/Arrays"'

def call(op, body):
    act = f"http://tools.rki.de/SurvStat/SurvStatWebService/{op}"
    env = f'<s:Envelope {NS}><s:Header><w:Action>{act}</w:Action><w:To>{URL}</w:To></s:Header><s:Body><r:{op}><r:request>{body}</r:request></r:{op}></s:Body></s:Envelope>'
    req = urllib.request.Request(URL, env.encode(), {"Content-Type": f'application/soap+xml; charset=utf-8; action="{act}"'})
    try: return ET.fromstring(urllib.request.urlopen(req, timeout=300).read())
    except urllib.error.HTTPError as e: sys.exit(f"{op}: HTTP {e.code}: " + re.sub(r"<[^>]+>", " ", e.read().decode())[:600])

def local(e): return e.tag.rsplit("}", 1)[-1]
def kids(e, name): return [c for c in e.iter() if local(c) == name]
def text(e, name): return next((c.text for c in e if local(c) == name), None)

def hier():
    for h in kids(call("GetAllHierarchies", "<m:Cube>SurvStat</m:Cube><m:Language>English</m:Language>"), "Hierarchy"):
        print(text(h, "Id"), "|", text(h, "Caption"))

def members(hid):
    root = call("GetAllHierarchyMembers", f"<m:Cube>SurvStat</m:Cube><m:HierarchyId>{hid}</m:HierarchyId><m:Language>English</m:Language>")
    for h in kids(root, "HierarchyMember"):
        print(text(h, "Id"), "|", text(h, "Caption"))

def dim(hid): return re.match(r"\[([^\]]+)\]", hid).group(1)

def flt(hid, member):
    return (f"<m:KeyValueOfFilterCollectionKeyFilterMemberCollectionb2rWaiIW><m:Key><m:DimensionId>[{dim(hid)}]</m:DimensionId>"
            f"<m:HierarchyId>{hid}</m:HierarchyId></m:Key><m:Value><m:string>{escape(member)}</m:string></m:Value>"
            f"</m:KeyValueOfFilterCollectionKeyFilterMemberCollectionb2rWaiIW>")

def fetch(disease, out, y0="2001", y1="2025"):
    """Weekly counts by federal state, one request per year; writes long CSV state,year,week,count."""
    dis = "[PathogenOut].[KategorieNz].[Krankheit DE]"; yr = "[ReportingDate].[WeekYear].[WeekYear]"
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["state", "year", "week", "count"])
        for y in range(int(y0), int(y1) + 1):
            body = ("<m:ColumnHierarchy>[DeutschlandNodes].[Kreise71Web].[FedStateKey71]</m:ColumnHierarchy><m:Cube>SurvStat</m:Cube>"
                    f"<m:HierarchyFilters>{flt(dis, dis + '.&[' + disease + ']')}{flt(yr, '[ReportingDate].[WeekYear].&[' + str(y) + ']')}</m:HierarchyFilters>"
                    "<m:IncludeNullColumns>true</m:IncludeNullColumns><m:IncludeNullRows>true</m:IncludeNullRows>"
                    "<m:IncludeTotalColumn>false</m:IncludeTotalColumn><m:IncludeTotalRow>false</m:IncludeTotalRow>"
                    "<m:Language>English</m:Language><m:Measures>Count</m:Measures>"
                    "<m:RowHierarchy>[ReportingDate].[Week].[Week]</m:RowHierarchy>")
            root = call("GetOlapData", body)
            cols = [text(c, "Caption") for c in kids(root, "QueryResultColumn")]
            n = 0
            for r in kids(root, "QueryResultRow"):
                vals = [c.text for v in r if local(v) == "Values" for c in v]
                for st, v in zip(cols, vals):
                    w.writerow([st, y, text(r, "Caption"), v or ""]); n += 1
            print(y, len(cols), "states", n, "cells", file=sys.stderr)

if __name__ == "__main__":
    {"hier": hier, "members": members, "fetch": fetch}[sys.argv[1]](*sys.argv[2:])

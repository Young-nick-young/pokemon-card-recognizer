"""Generate an ME:1-derived presentation plan for NEW standard-layout tabs.

Pure request builder: never calls Google, modifies an existing sheet, or writes
inventory/prices. Apply only to an isolated new tab whose top 11 rows are empty
and whose numerical destination and dimensions have been independently verified.
Special layouts require separate review.
"""
from __future__ import annotations

def rgb(h):
    return dict(zip(("red","green","blue"), (int(h[i:i+2],16)/255 for i in (0,2,4))))

DARK="244C3C"
TEXT="26382C"
BORDER="CCD6CE"
OWNED="B7D9C2"
ZERO="E8F3EB"
BLANK="E2E5E8"
TOTAL="F1F5F2"

def visual_spec(plan,title,code):
    n=plan["endRow"]
    if plan["headerRow"]!=12 or plan["startRow"]!=13 or len(plan["columns"])!=17 or n!=12+len(plan["rows"]) or n<13:
        raise ValueError("New standard-layout plan required")
    if not isinstance(title,str) or not title.strip() or not isinstance(code,str) or not code.strip():
        raise ValueError("Set title and code required")
    return {
        "visualVersion":1,"setId":plan["setId"],"sheetName":plan["sheetName"],
        "endRow":n,"title":title,"subtitle":code,
        "freezeRows":12,"hideGridlines":True,
        "columnWidths":[c["widthPx"] for c in plan["columns"]],
        "rowHeights":plan["rowHeights"],
        "summaries":[
            ["Set size",4,0,f"=COUNTA(Q13:Q{n})","0"],
            ["Unique cards owned",4,6,f'=COUNTIF(J13:J{n},">0")',"0"],
            ["Completion",4,12,"=IFERROR(G5/A5,0)","0.0%"],
            ["Total Bulk Copies",7,0,f"=SUM(J13:J{n})","0"],
            ["Normal",7,6,f"=SUM(F13:F{n})","0"],
            ["Holo",7,12,f"=SUM(H13:H{n})","0"],
            ["Reverse Holo",10,0,f"=SUM(G13:G{n})","0"],
            ["Total Bulk Value",10,6,f"=SUM(O13:O{n})",'"BHD "0.000'],
        ],
        "quantityRules":[
            ["=AND(ISNUMBER(F13),F13>0)",OWNED],
            ["=AND(ISNUMBER(F13),F13=0)",ZERO],
            ["=ISBLANK(F13)",BLANK],
        ],
    }

def format_requests(spec,sheet_id,*,new_tab_verified,summary_empty,existing_rule_count):
    """Return Sheets batchUpdate requests; caller verifies a fresh target.
    Do not reuse this initializer for existing inventory sheets.
    """
    if type(sheet_id) is not int or sheet_id<0 or new_tab_verified is not True or summary_empty is not True or existing_rule_count!=0:
        raise ValueError("Refuse formatting without a verified new tab and empty summary/rules")
    n=spec["endRow"]
    def gr(r0,r1,c0,c1):
        return {"sheetId":sheet_id,"startRowIndex":r0,"endRowIndex":r1,"startColumnIndex":c0,"endColumnIndex":c1}
    def fmt(r0,r1,c0,c1,style):
        return {"repeatCell":{"range":gr(r0,r1,c0,c1),"cell":{"userEnteredFormat":style},"fields":",".join("userEnteredFormat."+k for k in style)}}
    def put(r,c,v,formula=False):
        return {"updateCells":{"start":{"sheetId":sheet_id,"rowIndex":r,"columnIndex":c},"rows":[{"values":[{"userEnteredValue":{"formulaValue" if formula else "stringValue":v}}]}],"fields":"userEnteredValue"}}
    def merge(r,c,end):
        return {"mergeCells":{"range":gr(r,r+1,c,end),"mergeType":"MERGE_ALL"}}
    def dim(kind,start,end,px):
        return {"updateDimensionProperties":{"range":{"sheetId":sheet_id,"dimension":kind,"startIndex":start,"endIndex":end},"properties":{"pixelSize":px},"fields":"pixelSize"}}
    base={"fontFamily":"Roboto","fontSize":10,"foregroundColor":rgb(TEXT)}
    white=rgb("FFFFFF")
    req=[{"updateSheetProperties":{"properties":{"sheetId":sheet_id,"gridProperties":{"frozenRowCount":12,"hideGridlines":True}},"fields":"gridProperties.frozenRowCount,gridProperties.hideGridlines"}},
         fmt(0,n,0,17,{"textFormat":base,"verticalAlignment":"MIDDLE"}),
         fmt(0,2,0,17,{"backgroundColor":rgb(DARK),"textFormat":{**base,"foregroundColor":white,"bold":True,"fontSize":14}}),
         merge(0,0,17),merge(1,0,17),put(0,0,spec["title"]),put(1,0,spec["subtitle"]),
         fmt(11,12,0,17,{"backgroundColor":rgb(DARK),"textFormat":{**base,"foregroundColor":white,"bold":True},"horizontalAlignment":"CENTER","wrapStrategy":"WRAP"}),
         fmt(12,n,9,10,{"backgroundColor":rgb(TOTAL)}),
         fmt(12,n,14,15,{"backgroundColor":rgb(TOTAL)}),
         fmt(12,n,1,2,{"numberFormat":{"type":"NUMBER","pattern":"000"}}),
         fmt(12,n,5,10,{"numberFormat":{"type":"NUMBER","pattern":"0"}}),
         fmt(12,n,10,15,{"numberFormat":{"type":"NUMBER","pattern":"0.000"}})]
    border={"style":"SOLID","color":rgb(BORDER)}
    req.append({"updateBorders":{"range":gr(11,n,0,17),**{k:border for k in ("top","bottom","left","right","innerHorizontal","innerVertical")}}})
    for c,width in enumerate(spec["columnWidths"]):
        req.append(dim("COLUMNS",c,c+1,width))
    for h in spec["rowHeights"].values():
        start=h.get("start",h.get("row"))
        end=h.get("end",h.get("row"))
        req.append(dim("ROWS",start-1,end,h["pixelSize"]))
    for label,row,col,formula,pattern in spec["summaries"]:
        end=min(col+5,17)
        req.extend([merge(row-1,col,end),merge(row,col,end),put(row-1,col,label),put(row,col,formula,True),
                    fmt(row-1,row+1,col,end,{"backgroundColor":rgb(TOTAL),"horizontalAlignment":"CENTER","textFormat":{**base,"bold":True}}),
                    fmt(row,row+1,col,end,{"numberFormat":{"type":"PERCENT" if "%" in pattern else "NUMBER","pattern":pattern}})])
    for i,(formula,color) in enumerate(spec["quantityRules"]):
        req.append({"addConditionalFormatRule":{"index":i,"rule":{"ranges":[gr(12,n,5,9)],"booleanRule":{"condition":{"type":"CUSTOM_FORMULA","values":[{"userEnteredValue":formula}]},"format":{"backgroundColor":rgb(color)}}}}})
    return req

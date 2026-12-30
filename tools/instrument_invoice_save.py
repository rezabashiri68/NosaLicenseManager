from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = p.read_text(encoding="utf-8")
a = s.index("    private void saleForm(long editId)")
b = s.index("    private int parseIntSafe", a)
part = s[a:b]

start = "dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{"
end = "}));dlg.show();"
if part.count(start) != 1 or part.count(end) != 1:
    raise SystemExit("Expected unique invoice-save handler was not found; source left unchanged.")

part = part.replace(start, start + 'String saveStage="validation";try{', 1)
part = part.replace(
    "org.json.JSONArray ja=new org.json.JSONArray();",
    'saveStage="build-invoice-data";org.json.JSONArray ja=new org.json.JSONArray();', 1)
part = part.replace(
    "String sellerSnapshot=originalSellerSnapshot;",
    'saveStage="capture-seller-and-buyer-snapshots";String sellerSnapshot=originalSellerSnapshot;', 1)
old = 'if(editId<0){x.put("invoice_no",nextInvoiceNumber());db.getWritableDatabase().insert("sales",null,x);}else db.getWritableDatabase().update("sales",x,"id=?",new String[]{String.valueOf(editId)});dlg.dismiss();toast(editId<0?"فاکتور ثبت شد.":"فاکتور اصلاح شد.");showPage("فروش");'
new = 'saveStage="database-write";if(editId<0){saveStage="generate-invoice-number";String generatedInvoiceNo=nextInvoiceNumber();saveStage="insert-invoice-row";x.put("invoice_no",generatedInvoiceNo);long insertedId=db.getWritableDatabase().insert("sales",null,x);if(insertedId<0)throw new android.database.SQLException("SQLite insert returned -1");android.util.Log.i("NosaInvoiceSave","Invoice inserted successfully; row id="+insertedId);}else{int updatedRows=db.getWritableDatabase().update("sales",x,"id=?",new String[]{String.valueOf(editId)});android.util.Log.i("NosaInvoiceSave","Invoice update completed; rows="+updatedRows);}saveStage="close-dialog-and-refresh-sales";dlg.dismiss();toast(editId<0?"فاکتور ثبت شد.":"فاکتور اصلاح شد.");showPage("فروش");'
if part.count(old) != 1:
    raise SystemExit("Expected database-write statement not found exactly once.")
part = part.replace(old, new, 1)
part = part.replace(
    end,
    '}catch(Exception ex){android.util.Log.e("NosaInvoiceSave","Invoice save failed at stage: "+saveStage,ex);java.io.StringWriter sw=new java.io.StringWriter();java.io.PrintWriter pw=new java.io.PrintWriter(sw);ex.printStackTrace(pw);pw.flush();android.widget.TextView detail=new android.widget.TextView(MainActivity.this);detail.setText("مرحله: "+saveStage+"\\nنوع خطا: "+ex.getClass().getName()+"\\nشرح: "+(ex.getMessage()==null?"بدون شرح":ex.getMessage())+"\\n\\nجزئیات فنی:\\n"+sw.toString());detail.setTextIsSelectable(true);int dp=(int)(16*getResources().getDisplayMetrics().density);detail.setPadding(dp,dp,dp,dp);new AlertDialog.Builder(MainActivity.this).setTitle("خطا در ثبت فاکتور").setView(detail).setPositiveButton("باشه",null).show();}}));dlg.show();',
    1)
s = s[:a] + part + s[b:]
p.write_text(s, encoding="utf-8")
print("Instrumented invoice-save handler:", p)

# Temporary source inspection: print the live money formatter and invoice discount wiring.
src = p.read_text(encoding="utf-8")
for label, start_token, end_token in [
    ("PARSE_AMOUNT_AND_FORMATTER", "    private long parseAmount(", "    private String jalaliToday()"),
    ("INVOICE_DISCOUNT_WIRING", "        String[] discountTypes=", "        Runnable calculate="),
    ("INVOICE_CALCULATION", "        Runnable calculate=", "        discountPicker.setOnClickListener")
]:
    start = src.find(start_token)
    end = src.find(end_token, start + 1)
    if start >= 0 and end > start:
        print("\\n===== " + label + " =====\\n" + src[start:end])
    else:
        print("SOURCE INSPECTION ANCHOR MISSING: " + label)

# Print the complete live invoice save handler and suspicious numeric casts.
src = p.read_text(encoding="utf-8")
method_start = src.find("    private void saleForm(long editId)")
method_end = src.find("    private int parseIntSafe", method_start)
if method_start < 0 or method_end < 0:
    raise SystemExit("Live invoice form boundaries not found during source inspection")
print("\\n===== LIVE_INVOICE_FORM =====\\n" + src[method_start:method_end])
import re
for match in re.finditer(r"\\([^)]*(?:Long|Integer)[^)]*\\)\\s*[A-Za-z_$][\\w$]*", src):
    print("SUSPICIOUS_NUMERIC_CAST:", src[max(0, match.start()-160):min(len(src), match.end()+180)])

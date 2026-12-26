from pathlib import Path
p=Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
s=p.read_text(encoding="utf-8")
a="private void showCustomerLicenseSummary(long customerDbId,EditText customerNameField){"
b="private void showCustomerLicenseSummary(long customerDbId,String customerName){"
if a not in s: raise SystemExit("customer summary signature not found")
s=s.replace(a,b,1)
a='setTitle("وضعیت مجوز — "+customerNameField.getText().toString())'
b='setTitle("وضعیت مجوز — "+customerName)'
if a not in s: raise SystemExit("customer summary title not found")
s=s.replace(a,b,1)
p.write_text(s,encoding="utf-8")
print("Fixed customer summary argument type.")

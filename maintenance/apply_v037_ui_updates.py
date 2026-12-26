from pathlib import Path

p = Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
s = p.read_text(encoding="utf-8")

# Stamp the resulting app as version 0.3.7.
gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
if "versionCode 8" not in g or "versionName \'0.3.6\'" not in g:
    raise SystemExit("Unexpected app version in source archive")
g = g.replace("versionCode 8", "versionCode 9", 1).replace("versionName \'0.3.6\'", "versionName \'0.3.7\'", 1)
gradle.write_text(g, encoding="utf-8")

def replace_once(old, new, label):
    global s
    if old not in s:
        raise SystemExit("Patch anchor not found: " + label)
    s = s.replace(old, new, 1)

# Header: lower the branding and enlarge the logo.
replace_once("header.setPadding(dp(18),dp(30),dp(18),dp(8));", "header.setPadding(dp(18),dp(42),dp(18),dp(8));", "header padding")
replace_once("header.addView(logo,lp(50,50));", "header.addView(logo,lp(68,68));", "header logo size")
replace_once("new LinearLayout.LayoutParams(0,dp(52),1); bp.leftMargin=", "new LinearLayout.LayoutParams(0,dp(68),1); bp.leftMargin=", "header title height")
replace_once("header.addView(bell,lp(34,52)); root.addView(header,lp(-1,96));", "header.addView(bell,lp(34,68)); root.addView(header,lp(-1,116));", "header container height")

# Make customer/product selection controls more readable.
replace_once(
    'TextView choice=text(hint+"  ▾",14,MUTED,false); android.graphics.drawable.GradientDrawable choiceBg=bg(Color.WHITE,12); choiceBg.setStroke(dp(1),Color.rgb(190,201,215)); choice.setBackground(choiceBg); pad(choice,14,17); final int[] selected={-1};',
    'TextView choice=text(hint+"  ▾",15,MUTED,false); choice.setMaxLines(2); choice.setEllipsize(android.text.TextUtils.TruncateAt.END); choice.setMinHeight(dp(60)); android.graphics.drawable.GradientDrawable choiceBg=bg(Color.WHITE,12); choiceBg.setStroke(dp(1),Color.rgb(160,177,199)); choice.setBackground(choiceBg); pad(choice,14,10); final int[] selected={-1};',
    "picker style"
)
replace_once('box.addView(cp,lp(-1,48));', 'box.addView(cp,lp(-1,62));', "customer picker height")
replace_once('box.addView(pp,lp(-1,48));', 'box.addView(pp,lp(-1,62));', "product picker height")

# Keep the active-license switch as the final action in the license tab.
replace_once('            action("انتخاب / تغییر مجوز فعال","▤",()->chooseLicenseProfile());\n', '', "remove active-license action from top")
replace_once(
    'c.close(); }\n        else { title("بیشتر"',
    'c.close(); action("انتخاب / تغییر مجوز فعال","▤",()->chooseLicenseProfile()); }\n        else { title("بیشتر"',
    "move active-license action to end"
)
replace_once(
    'new AlertDialog.Builder(this).setTitle("انتخاب مجوز مشتری").setSingleChoiceItems(labels,-1,(d,w)->{d.dismiss();loadActivationState(ids[w]);licensePrefs().edit().putString("active_license_id",activeLicenseId).apply();showPage("مجوزها");}).setNegativeButton("انصراف",null).show();',
    'int checkedIndex=-1;for(int i=0;i<ids.length;i++)if(ids[i].equals(activeLicenseId)){checkedIndex=i;break;}\n        new AlertDialog.Builder(this).setTitle("انتخاب مجوز مشتری").setSingleChoiceItems(labels,checkedIndex,(d,w)->{d.dismiss();loadActivationState(ids[w]);licensePrefs().edit().putString("active_license_id",activeLicenseId).apply();toast("مجوز فعال تغییر کرد.");showPage("مجوزها");}).setNegativeButton("انصراف",null).show();',
    "active-license chooser feedback"
)

# Persian date conversion and a native Jalali picker backed by Android ICU PersianCalendar.
helpers = r'''
    private int[] jalaliCalendarInfo(int jy){
        int[] breaks={-61,9,38,199,426,686,756,818,1111,1181,1210,1635,2060,2097,2192,2262,2324,2394,2456,3178};
        if(jy<breaks[0]||jy>=breaks[breaks.length-1])throw new IllegalArgumentException("سال شمسی خارج از محدوده است.");
        int gy=jy+621,leapJ=-14,jp=breaks[0],jump=0;
        for(int i=1;i<breaks.length;i++){int jm=breaks[i];jump=jm-jp;if(jy<jm)break;leapJ+=Math.floorDiv(jump,33)*8+Math.floorDiv(Math.floorMod(jump,33),4);jp=jm;}
        int n=jy-jp;leapJ+=Math.floorDiv(n,33)*8+Math.floorDiv(Math.floorMod(n,33)+3,4);
        if(Math.floorMod(jump,33)==4&&jump-n==4)leapJ++;
        int leapG=Math.floorDiv(gy,4)-Math.floorDiv((Math.floorDiv(gy,100)+1)*3,4)-150;
        int march=20+leapJ-leapG;
        if(jump-n<6)n=n-jump+Math.floorDiv(jump+4,33)*33;
        int leap=(Math.floorMod(n+1,33)-1)%4;if(leap==-1)leap=4;
        return new int[]{gy,march,leap};
    }
    private String isoToJalali(String iso){
        try{
            java.text.SimpleDateFormat f=new java.text.SimpleDateFormat("yyyy-MM-dd",Locale.US);f.setLenient(false);f.setTimeZone(java.util.TimeZone.getTimeZone("UTC"));Date date=f.parse(iso);
            Calendar g=Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC"),Locale.US);g.setTime(date);
            int gy=g.get(Calendar.YEAR),gm=g.get(Calendar.MONTH)+1,gd=g.get(Calendar.DAY_OF_MONTH);
            int jy=gy-621;String guess=jalaliTodayForGregorian(gy,gm,gd);return guess;
        }catch(Exception e){return jalaliToday();}
    }
    private String jalaliTodayForGregorian(int gy,int gm,int gd){
        int jy=gy-621;int[] info=jalaliCalendarInfo(jy);int march=info[1];
        Calendar start=Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC"),Locale.US);start.clear();start.set(jy+621,Calendar.MARCH,march);
        Calendar current=Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC"),Locale.US);current.clear();current.set(gy,gm-1,gd);
        long days=(current.getTimeInMillis()-start.getTimeInMillis())/86400000L;
        if(days<0){jy--;info=jalaliCalendarInfo(jy);start.clear();start.set(jy+621,Calendar.MARCH,info[1]);days=(current.getTimeInMillis()-start.getTimeInMillis())/86400000L;}
        int jm,jd;if(days<186){jm=1+(int)(days/31);jd=1+(int)(days%31);}else{days-=186;jm=7+(int)(days/30);jd=1+(int)(days%30);}
        return String.format(Locale.US,"%04d/%02d/%02d",jy,jm,jd);
    }
    private String jalaliToIso(String jalali){
        try{
            String normalized=jalali.trim().replace('۰','0').replace('۱','1').replace('۲','2').replace('۳','3').replace('۴','4').replace('۵','5').replace('۶','6').replace('۷','7').replace('۸','8').replace('۹','9').replace('٠','0').replace('١','1').replace('٢','2').replace('٣','3').replace('٤','4').replace('٥','5').replace('٦','6').replace('٧','7').replace('٨','8').replace('٩','9');
            String[] a=normalized.replace('-','/').split("/");if(a.length!=3)return null;int jy=Integer.parseInt(a[0]),jm=Integer.parseInt(a[1]),jd=Integer.parseInt(a[2]);
            if(jm<1||jm>12||jd<1)return null;int max=jm<=6?31:jm<=11?30:(jalaliCalendarInfo(jy)[2]==0?30:29);if(jd>max)return null;
            int[] info=jalaliCalendarInfo(jy);int days=jm<=6?(jm-1)*31+jd-1:186+(jm-7)*30+jd-1;
            Calendar g=Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC"),Locale.US);g.clear();g.set(info[0],Calendar.MARCH,info[1]+days);
            java.text.SimpleDateFormat f=new java.text.SimpleDateFormat("yyyy-MM-dd",Locale.US);f.setTimeZone(java.util.TimeZone.getTimeZone("UTC"));return f.format(g.getTime());
        }catch(Exception e){return null;}
    }
    private EditText addJalaliDateField(LinearLayout box,String label,String initialIso){
        box.addView(text(label,13,INK,true),lp(-1,28));LinearLayout r=row();EditText input=field("تاریخ شمسی: ۱۴۰۵/۰۱/۰۱",InputType.TYPE_CLASS_DATETIME);input.setText(isoToJalali(initialIso));LinearLayout.LayoutParams ep=new LinearLayout.LayoutParams(0,dp(58),1);ep.bottomMargin=dp(14);r.addView(input,ep);Button pick=new Button(this);pick.setText("تقویم");r.addView(pick,lp(88,58));pick.setOnClickListener(v->showJalaliPicker(input));box.addView(r,lp(-1,-2));return input;
    }
    private void showJalaliPicker(EditText target){
        String today=jalaliToday();int year=1405,month=1,day=1;try{String[] t=today.split("/");year=Integer.parseInt(t[0]);month=Integer.parseInt(t[1]);day=Integer.parseInt(t[2]);}catch(Exception ignored){}
        String existing=target.getText().toString().trim();try{String norm=existing.replace('۰','0').replace('۱','1').replace('۲','2').replace('۳','3').replace('۴','4').replace('۵','5').replace('۶','6').replace('۷','7').replace('۸','8').replace('۹','9');String[] a=norm.split("[/\\\\-]");if(a.length==3){year=Integer.parseInt(a[0]);month=Integer.parseInt(a[1]);day=Integer.parseInt(a[2]);}}catch(Exception ignored){}
        LinearLayout panel=row();panel.setGravity(Gravity.CENTER);NumberPicker yp=new NumberPicker(this),mp=new NumberPicker(this),dpick=new NumberPicker(this);
        yp.setMinValue(1300);yp.setMaxValue(1500);yp.setValue(Math.max(1300,Math.min(1500,year)));mp.setMinValue(1);mp.setMaxValue(12);mp.setDisplayedValues(new String[]{"فروردین","اردیبهشت","خرداد","تیر","مرداد","شهریور","مهر","آبان","آذر","دی","بهمن","اسفند"});mp.setValue(Math.max(1,Math.min(12,month)));
        Runnable updateDays=()->{int max=mp.getValue()<=6?31:mp.getValue()<=11?30:(jalaliCalendarInfo(yp.getValue())[2]==0?30:29);dpick.setMinValue(1);dpick.setMaxValue(max);if(dpick.getValue()>max)dpick.setValue(max);};
        dpick.setMinValue(1);dpick.setMaxValue(31);dpick.setValue(Math.max(1,Math.min(31,day)));yp.setOnValueChangedListener((p,o,n)->updateDays.run());mp.setOnValueChangedListener((p,o,n)->updateDays.run());updateDays.run();
        panel.addView(dpick,new LinearLayout.LayoutParams(0,dp(150),1));panel.addView(mp,new LinearLayout.LayoutParams(0,dp(150),1));panel.addView(yp,new LinearLayout.LayoutParams(0,dp(150),1));
        new AlertDialog.Builder(this).setTitle("انتخاب تاریخ شمسی").setView(panel).setNegativeButton("انصراف",null).setPositiveButton("انتخاب",(d,w)->{String value=String.format(Locale.US,"%04d/%02d/%02d",yp.getValue(),mp.getValue(),dpick.getValue());if(jalaliToIso(value)==null){toast("تاریخ شمسی معتبر نیست.");return;}target.setText(value);}).show();
    }
'''

replace_once('    private void licenseIssueForm(){\n', helpers + '    private void licenseIssueForm(){\n', "Jalali date helpers")

replace_once(
    '        EditText expiry=field("تاریخ پایان اشتراک میلادی: YYYY-MM-DD",InputType.TYPE_CLASS_DATETIME);expiry.setText(new SimpleDateFormat("yyyy-MM-dd",Locale.US).format(new Date(System.currentTimeMillis()+365L*24*60*60*1000)));box.addView(expiry);\n        EditText updates=field("پایان به‌روزرسانی میلادی (اختیاری): YYYY-MM-DD",InputType.TYPE_CLASS_DATETIME);updates.setText(expiry.getText());box.addView(updates);',
    '        String defaultExpiry=new SimpleDateFormat("yyyy-MM-dd",Locale.US).format(new Date(System.currentTimeMillis()+365L*24*60*60*1000));\n        EditText expiry=addJalaliDateField(box,"تاریخ پایان اشتراک (شمسی)",defaultExpiry);\n        EditText updates=addJalaliDateField(box,"پایان به‌روزرسانی (شمسی، اختیاری)",defaultExpiry);',
    "replace Gregorian date fields"
)
replace_once(
    '            boolean subscription=term.getSelectedItemPosition()==1;String exp=expiry.getText().toString().trim();\n            if(subscription&&!validIsoDate(exp)){expiry.setError("تاریخ را به شکل YYYY-MM-DD وارد کن.");return;}\n            String upd=updates.getText().toString().trim();if(!upd.isEmpty()&&!validIsoDate(upd)){updates.setError("تاریخ را به شکل YYYY-MM-DD وارد کن.");return;}',
    '            boolean subscription=term.getSelectedItemPosition()==1;String expJalali=expiry.getText().toString().trim();String exp=jalaliToIso(expJalali);\n            if(subscription&&exp==null){expiry.setError("تاریخ شمسی معتبر وارد کن؛ نمونه ۱۴۰۵/۰۱/۰۱");return;}\n            String updJalali=updates.getText().toString().trim();String upd=updJalali.isEmpty()?"":jalaliToIso(updJalali);if(!updJalali.isEmpty()&&upd==null){updates.setError("تاریخ شمسی معتبر وارد کن.");return;}',
    "convert Jalali dates to ISO before signing"
)
replace_once(
    '        }));dlg.show();\n    }\n    private boolean validIsoDate(String value)',
    '        }));dlg.show();android.view.Window window=dlg.getWindow();if(window!=null)window.setLayout((int)(getResources().getDisplayMetrics().widthPixels*0.94),android.view.WindowManager.LayoutParams.WRAP_CONTENT);\n    }\n    private boolean validIsoDate(String value)',
    "widen license dialog"
)

p.write_text(s, encoding="utf-8")
print("Applied Nosa License Manager UI and Jalali date updates.")

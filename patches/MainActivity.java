package com.nosa.licensemanager;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.os.Build;
import android.content.DialogInterface;
import android.content.SharedPreferences;
import java.security.MessageDigest;
import java.util.UUID;
import java.util.concurrent.Executor;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import android.graphics.Typeface;
import android.graphics.Color;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import android.text.InputType;
import android.text.TextWatcher;
import android.text.Editable;
import java.util.Calendar;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class MainActivity extends Activity {
    private static final int RED = Color.rgb(198,40,40), GOLD = Color.rgb(194,139,0), INK = Color.rgb(32,36,43), MUTED = Color.rgb(105,113,125), BG = Color.rgb(245,246,248);
    private LinearLayout root, content, nav;
    private DB db;
    private String current = "خانه";

    @Override public void onCreate(Bundle state) { super.onCreate(state); getWindow().setStatusBarColor(BG); getWindow().setNavigationBarColor(Color.WHITE); getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR); db = new DB(); authenticateOrSetup(); }

    private SharedPreferences securityPrefs(){ return getSharedPreferences("nosa_security",MODE_PRIVATE); }
    private String passwordHash(String salt,String password){ try{MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] bytes=md.digest((salt+password).getBytes("UTF-8"));StringBuilder out=new StringBuilder();for(byte b:bytes)out.append(String.format(Locale.US,"%02x",b));return out.toString();}catch(Exception e){return "";} }
    private void authenticateOrSetup(){SharedPreferences p=securityPrefs();if(!p.contains("password_hash")){setupPassword();return;}if(p.getBoolean("biometric_enabled",false)&&Build.VERSION.SDK_INT>=28){startBiometricLogin();}else showPasswordLogin();}
    private void addBrandLogo(LinearLayout box){ImageView logo=new ImageView(this);logo.setImageResource(com.nosa.licensemanager.R.drawable.nosa_logo);logo.setScaleType(ImageView.ScaleType.FIT_CENTER);LinearLayout.LayoutParams p=lp(112,112);p.gravity=Gravity.CENTER;p.bottomMargin=dp(8);box.addView(logo,p);}
    private void setupPassword(){LinearLayout box=column();pad(box,18,10);addBrandLogo(box);EditText pass=field("تعیین رمز عبور برنامه",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);EditText confirm=field("تکرار رمز عبور",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);box.addView(pass);box.addView(confirm);AlertDialog dlg=new AlertDialog.Builder(this).setTitle("راه‌اندازی امن برنامه").setMessage("برای ورود به برنامه، یک رمز عبور تعیین کن.").setView(box).setCancelable(false).setPositiveButton("ذخیره رمز",null).create();dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{String a=pass.getText().toString(),b=confirm.getText().toString();if(a.length()<4){toast("رمز عبور باید حداقل ۴ نویسه باشد.");return;}if(!a.equals(b)){toast("تکرار رمز عبور مطابقت ندارد.");return;}String salt=UUID.randomUUID().toString();securityPrefs().edit().putString("password_salt",salt).putString("password_hash",passwordHash(salt,a)).apply();dlg.dismiss();askEnableBiometric();}));dlg.show();}
    private void askEnableBiometric(){if(Build.VERSION.SDK_INT>=28){new AlertDialog.Builder(this).setTitle("ورود با اثر انگشت").setMessage("آیا می‌خواهی ورود با اثر انگشت یا احراز هویت بیومتریک گوشی هم فعال شود؟ در هر زمان می‌توانی از رمز عبور استفاده کنی.").setPositiveButton("فعال‌سازی",(d,w)->{securityPrefs().edit().putBoolean("biometric_enabled",true).apply();startBiometricLogin();}).setNegativeButton("فعلاً نه",(d,w)->showPage("خانه")).show();}else showPage("خانه");}
    private void showPasswordLogin(){LinearLayout box=column();pad(box,18,10);addBrandLogo(box);EditText pass=field("رمز عبور برنامه",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);box.addView(pass);AlertDialog dlg=new AlertDialog.Builder(this).setTitle("ورود به Nosa License Manager").setView(box).setCancelable(false).setPositiveButton("ورود",null).create();dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{SharedPreferences p=securityPrefs();String expected=p.getString("password_hash","");if(passwordHash(p.getString("password_salt",""),pass.getText().toString()).equals(expected)){dlg.dismiss();showPage("خانه");}else{pass.setError("رمز عبور اشتباه است.");}}));dlg.show();}
    private void startBiometricLogin(){if(Build.VERSION.SDK_INT<28){showPasswordLogin();return;}try{Executor executor=command->runOnUiThread(command);android.hardware.biometrics.BiometricPrompt prompt=new android.hardware.biometrics.BiometricPrompt.Builder(this).setTitle("ورود امن").setSubtitle("Nosa License Manager").setDescription("برای ورود، اثر انگشت یا روش بیومتریک را تأیید کن.").setNegativeButton("ورود با رمز عبور",executor,(dialog,which)->showPasswordLogin()).build();prompt.authenticate(new android.os.CancellationSignal(),executor,new android.hardware.biometrics.BiometricPrompt.AuthenticationCallback(){@Override public void onAuthenticationSucceeded(android.hardware.biometrics.BiometricPrompt.AuthenticationResult result){runOnUiThread(()->showPage("خانه"));}@Override public void onAuthenticationError(int code,CharSequence message){runOnUiThread(()->{if(code==11||code==12)securityPrefs().edit().putBoolean("biometric_enabled",false).apply();showPasswordLogin();});}@Override public void onAuthenticationFailed(){runOnUiThread(()->toast("احراز هویت انجام نشد؛ دوباره تلاش کن."));}});}catch(Exception ex){showPasswordLogin();}}

    private int dp(float v) { return (int)(v * getResources().getDisplayMetrics().density + 0.5f); }
    private TextView text(String s, int size, int color, boolean bold) { TextView t = new TextView(this); t.setText(s); t.setTextSize(size); t.setTextColor(color); if (bold) t.setTypeface(Typeface.DEFAULT, Typeface.BOLD); t.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL); t.setTextDirection(View.TEXT_DIRECTION_RTL); return t; }
    private LinearLayout column() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    private LinearLayout row() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.HORIZONTAL); l.setGravity(Gravity.CENTER_VERTICAL); return l; }
    private void pad(View v, int h, int vert) { v.setPadding(dp(h),dp(vert),dp(h),dp(vert)); }
    private GradientDrawableBox bg(int color, int radius) { return new GradientDrawableBox(color, dp(radius)); }
    private static class GradientDrawableBox extends android.graphics.drawable.GradientDrawable { GradientDrawableBox(int c,int r){setColor(c);setCornerRadius(r);} }
    private LinearLayout.LayoutParams lp(int w,int h) { return new LinearLayout.LayoutParams(w<0?w:dp(w),h<0?h:dp(h)); }
    private void showPage(String page) {
        current=page; root=column(); root.setBackground(new android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM,new int[]{Color.rgb(247,249,252),Color.rgb(231,239,249)})); setContentView(root);
        LinearLayout header=row(); header.setPadding(dp(18),dp(28),dp(18),dp(12)); ImageView logo=new ImageView(this); logo.setImageResource(com.nosa.licensemanager.R.drawable.nosa_logo); logo.setScaleType(ImageView.ScaleType.FIT_CENTER); header.addView(logo,lp(38,38)); TextView brand=text("Nosa License Manager",18,RED,true); brand.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL); LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(0,dp(48),1); bp.leftMargin=dp(8); header.addView(brand,bp); TextView bell=text("●",18,GOLD,true); bell.setGravity(Gravity.CENTER); header.addView(bell,lp(34,48)); root.addView(header,lp(-1,88));
        ScrollView scroll=new ScrollView(this); content=column(); pad(content,18,8); scroll.addView(content); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        render(page);
        nav=row(); nav.setBackgroundColor(Color.WHITE); String[] tabs={"خانه","مشتریان","فروش","مجوزها","بیشتر"}; String[] icons={"⌂","♙","▣","◇","☰"};
        for(int i=0;i<tabs.length;i++){ final String p=tabs[i]; LinearLayout item=column(); item.setGravity(Gravity.CENTER); TextView ic=text(icons[i],21,p.equals(page)?RED:MUTED,true); ic.setGravity(Gravity.CENTER); TextView tx=text(p,11,p.equals(page)?RED:MUTED,p.equals(page)); tx.setGravity(Gravity.CENTER); item.addView(ic); item.addView(tx); item.setPadding(0,dp(7),0,dp(7)); item.setOnClickListener(v->showPage(p)); nav.addView(item,new LinearLayout.LayoutParams(0,dp(58),1)); }
        root.addView(nav,lp(-1,58));
    }
    private void title(String s,String sub){ content.addView(text(s,22,INK,true),lp(-1,42)); if(sub!=null) content.addView(text(sub,13,MUTED,false),lp(-1,28)); }
    private void card(View v){ v.setBackground(bg(Color.WHITE,18)); pad(v,15,13); LinearLayout.LayoutParams p=lp(-1,-2); p.bottomMargin=dp(10); content.addView(v,p); }
  private View metric(String label,String value,String icon,int color,Runnable onClick){
    LinearLayout c=column();
    TextView i=text(icon,22,color,true);
    c.addView(i);
    c.addView(text(value,27,INK,true));
    c.addView(text(label,12,MUTED,false));
    c.setBackground(bg(Color.WHITE,18));
    pad(c,15,13);
    c.setClickable(true); c.setFocusable(true); c.setOnClickListener(v->onClick.run());
    return c;
}
    private void action(String label,String icon,Runnable run){ TextView b=text(icon+"   "+label,15,RED,true); b.setBackground(bg(Color.WHITE,14)); pad(b,14,15); b.setOnClickListener(v->run.run()); LinearLayout.LayoutParams p=lp(-1,-2); p.bottomMargin=dp(9); content.addView(b,p); }
    private void render(String page){
        if(page.equals("خانه")){ LinearLayout hero=column(); pad(hero,16,14); android.graphics.drawable.GradientDrawable heroBackground = new android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM,new int[]{Color.rgb(190,218,250),Color.rgb(239,247,255)}); heroBackground.setCornerRadius(dp(18)); hero.setBackground(heroBackground); hero.addView(text("سلام، خوش آمدید",22,INK,true),lp(-1,38)); hero.addView(text("مدیریت فروش و مجوزها",13,Color.rgb(55,91,135),true),lp(-1,28)); LinearLayout.LayoutParams hp=lp(-1,-2); hp.bottomMargin=dp(12); content.addView(hero,hp); LinearLayout grid=row(); grid.setGravity(Gravity.TOP); LinearLayout left=column(),right=column(); grid.addView(right,new LinearLayout.LayoutParams(0,-2,1)); grid.addView(left,new LinearLayout.LayoutParams(0,-2,1)); right.addView(metric("کل مشتریان",db.count("customers"),"♙",RED,()->showPage("مشتریان"))); left.addView(metric("محصولات",db.count("products"),"▣",GOLD,()->showPage("محصولات"))); right.addView(metric("فاکتورهای ثبت‌شده",db.count("sales"),"▤",GOLD,()->showPage("فروش"))); left.addView(metric("درخواست‌های آزمایشی",db.count("requests"),"◇",RED,()->showPage("مجوزها"))); content.addView(grid); title("دسترسی سریع",null); action("ثبت مشتری","＋",()->customerForm()); action("ثبت فروش آزمایشی","＋",()->showPage("فروش")); action("مدیریت محصولات","▣",()->showPage("محصولات")); action("درخواست مجوز آزمایشی","◇",()->showPage("مجوزها")); }
        else if(page.equals("مشتریان")){ title("مشتریان","برای ویرایش یا حذف، روی مشتری بزن."); action("افزودن مشتری جدید","＋",()->customerForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT id,name,phone,email,address FROM customers ORDER BY id DESC",null); if(c.getCount()==0) empty("هنوز مشتری ثبت نشده است."); while(c.moveToNext()){ long id=c.getLong(0); String name=c.getString(1),phone=c.getString(2),email=c.getString(3),address=c.getString(4); LinearLayout box=column(); box.addView(text(name,16,INK,true)); box.addView(text(phone,13,MUTED,false)); if(email!=null&&!email.isEmpty())box.addView(text(email,12,MUTED,false)); if(address!=null&&!address.isEmpty())box.addView(text(address,12,MUTED,false)); box.setOnClickListener(v->customerActions(id,name,phone,email,address)); card(box);} c.close(); }
        else if(page.equals("محصولات")){ title("محصولات","فهرست محصولات و قیمت‌ها"); action("افزودن محصول جدید","＋",()->productForm()); Cursor pc=db.getReadableDatabase().rawQuery("SELECT id,name,price FROM products ORDER BY id DESC",null); if(pc.getCount()==0)empty("هنوز محصولی ثبت نشده است."); while(pc.moveToNext()){long productId=pc.getLong(0); String productName=pc.getString(1), productPrice=pc.getString(2); LinearLayout b=column(); b.addView(text(productName,16,INK,true)); b.addView(text(formatAmount(parseAmount(productPrice))+" تومان",13,RED,true)); b.setOnClickListener(v->productActions(productId,productName,productPrice)); card(b);} pc.close(); }
        else if(page.equals("فروش")){ title("فروش و فاکتورها","نسخه آزمایشی آفلاین"); action("ثبت فروش آزمایشی","＋",()->saleForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT customer,product,amount,created FROM sales ORDER BY id DESC",null); if(c.getCount()==0)empty("هنوز فروشی ثبت نشده است."); while(c.moveToNext()){LinearLayout b=column();b.addView(text(c.getString(0)+" — "+c.getString(1),15,INK,true));b.addView(text(formatAmount(parseAmount(c.getString(2)))+" تومان",14,RED,true));b.addView(text(c.getString(3),11,MUTED,false));card(b);}c.close(); }
        else if(page.equals("مجوزها")){ title("مدیریت مجوزها","محیط آزمایشی؛ صدور واقعی هنوز فعال نیست."); action("ثبت درخواست آزمایشی","＋",()->requestForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT customer,product,device,status FROM requests ORDER BY id DESC",null); if(c.getCount()==0)empty("درخواستی ثبت نشده است."); while(c.moveToNext()){LinearLayout b=column();b.addView(text(c.getString(0)+" — "+c.getString(1),15,INK,true));b.addView(text("سیستم: "+c.getString(2),12,MUTED,false));b.addView(text(c.getString(3),12,GOLD,true));card(b);}c.close(); }
        else { title("بیشتر","امکانات نسخه‌های بعدی"); action("مدیریت محصولات و قیمت‌ها","▣",()->showPage("محصولات")); action("تنظیمات امنیت و ورود","⚿",()->securitySettings()); action("گزارش مالی","▤",()->new AlertDialog.Builder(this).setMessage("گزارش مالی در نسخه بعدی تکمیل می‌شود.").setPositiveButton("باشه",null).show()); action("پشتیبان‌گیری و بازیابی","◈",()->new AlertDialog.Builder(this).setMessage("پشتیبان‌گیری رمزگذاری‌شده در مرحله بعد اضافه می‌شود.").setPositiveButton("باشه",null).show()); action("تنظیمات فروشنده","⚙",()->new AlertDialog.Builder(this).setMessage("تنظیمات فروشنده در نسخه بعدی تکمیل می‌شود.").setPositiveButton("باشه",null).show()); }
    }
    private void showSearchablePicker(String title, String[] values, java.util.function.Consumer<Integer> selected){
        LinearLayout box=column(); pad(box,12,8); EditText search=field("جست‌وجو...",InputType.TYPE_CLASS_TEXT); box.addView(search);
        ListView list=new ListView(this); ArrayAdapter<String> adapter=new ArrayAdapter<String>(this,android.R.layout.simple_list_item_1,values); list.setAdapter(adapter); box.addView(list,lp(-1,300));
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle(title).setView(box).setNegativeButton("انصراف",null).create();
        search.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){} public void onTextChanged(CharSequence s,int st,int before,int count){adapter.getFilter().filter(s);} public void afterTextChanged(Editable e){}});
        list.setOnItemClickListener((parent,view,position,id)->{String value=adapter.getItem(position); int original=-1; for(int i=0;i<values.length;i++) if(values[i].equals(value)){original=i;break;} if(original>=0){dlg.dismiss();selected.accept(original);}});
        dlg.show();
    }
    private TextView searchableChoice(String hint, String[] values, java.util.function.IntConsumer onSelected){
        TextView choice=text(hint+"  ▾",14,MUTED,false); choice.setBackground(bg(BG,12)); pad(choice,12,15); final int[] selected={-1};
        choice.setOnClickListener(v->showSearchablePicker(hint,values,index->{selected[0]=index; choice.setText(values[index]+"  ▾"); choice.setTextColor(INK); onSelected.accept(index);}));
        choice.setTag(selected); return choice;
    }
    private void empty(String s){ TextView t=text(s,13,MUTED,false); t.setGravity(Gravity.CENTER); t.setBackground(bg(Color.WHITE,16)); pad(t,12,22); content.addView(t,lp(-1,-2)); }
    private EditText field(String hint,int type){ EditText e=new EditText(this);e.setSingleLine(true);e.setHint(hint);e.setTextSize(16);e.setInputType(type);e.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);e.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL);e.setPadding(dp(14),dp(8),dp(14),dp(8)); GradientDrawableBox fieldBg=new GradientDrawableBox(Color.WHITE,dp(12)); fieldBg.setStroke(dp(1.5f),Color.rgb(155,169,187)); e.setBackground(fieldBg); LinearLayout.LayoutParams p=lp(-1,60);p.bottomMargin=dp(11);return e; }
    private void dialog(String title, EditText[] fields, String[] keys, java.util.function.Consumer<String[]> save){ LinearLayout box=column();pad(box,18,10);for(EditText e:fields)box.addView(e,lp(-1,52));new AlertDialog.Builder(this).setTitle(title).setView(box).setNegativeButton("انصراف",null).setPositiveButton("ذخیره",(d,w)->{String[] vals=new String[fields.length];for(int i=0;i<fields.length;i++)vals[i]=fields[i].getText().toString().trim();save.accept(vals);showPage(current);}).show(); }
    private void customerForm(){EditText n=field("نام مشتری / شرکت *",InputType.TYPE_CLASS_TEXT),p=field("شماره تلفن *",InputType.TYPE_CLASS_PHONE),e=field("ایمیل (اختیاری)",InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS),a=field("آدرس (اختیاری)",InputType.TYPE_CLASS_TEXT);dialog("ثبت مشتری",new EditText[]{n,p,e,a},null,v->{if(v[0].isEmpty()||v[1].isEmpty()){toast("نام و شماره تلفن الزامی است.");return;}ContentValues x=new ContentValues();x.put("name",v[0]);x.put("phone",v[1]);x.put("email",v[2]);x.put("address",v[3]);db.getWritableDatabase().insert("customers",null,x);toast("مشتری ذخیره شد.");});}
    private void customerActions(long id,String name,String phone,String email,String address) {
        EditText n=field("نام مشتری / شرکت *",InputType.TYPE_CLASS_TEXT); n.setText(name);
        EditText p=field("شماره تلفن *",InputType.TYPE_CLASS_PHONE); p.setText(phone);
        EditText e=field("ایمیل (اختیاری)",InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS); e.setText(email==null?"":email);
        EditText a=field("آدرس (اختیاری)",InputType.TYPE_CLASS_TEXT); a.setText(address==null?"":address);
        LinearLayout box=column(); pad(box,18,10);
        box.addView(n); box.addView(p); box.addView(e); box.addView(a);
        new AlertDialog.Builder(this).setTitle("ویرایش مشتری").setView(box)
            .setNegativeButton("انصراف",null)
            .setNeutralButton("حذف مشتری",(d,w)->new AlertDialog.Builder(this)
                .setMessage("مشتری حذف شود؟")
                .setNegativeButton("انصراف",null)
                .setPositiveButton("حذف",(dd,ww)->{
                    db.getWritableDatabase().delete("customers","id=?",new String[]{String.valueOf(id)});
                    toast("مشتری حذف شد."); showPage("مشتریان");
                }).show())
            .setPositiveButton("ذخیره تغییرات",(d,w)->{
                if(n.getText().toString().trim().isEmpty()||p.getText().toString().trim().isEmpty()){
                    toast("نام و شماره تلفن الزامی است."); return;
                }
                ContentValues values=new ContentValues();
                values.put("name",n.getText().toString().trim());
                values.put("phone",p.getText().toString().trim());
                values.put("email",e.getText().toString().trim());
                values.put("address",a.getText().toString().trim());
                db.getWritableDatabase().update("customers",values,"id=?",new String[]{String.valueOf(id)});
                toast("اطلاعات مشتری اصلاح شد."); showPage("مشتریان");
            }).show();
    }

    private void productForm(){EditText n=field("نام محصول",InputType.TYPE_CLASS_TEXT),p=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);addMoneyFormatter(p);dialog("افزودن محصول",new EditText[]{n,p},null,v->{if(v[0].isEmpty())return;ContentValues x=new ContentValues();x.put("name",v[0]);x.put("price",String.valueOf(parseAmount(v[1])));db.getWritableDatabase().insert("products",null,x);toast("محصول ذخیره شد.");});}
    private void productActions(long id,String name,String price){EditText n=field("نام محصول",InputType.TYPE_CLASS_TEXT);n.setText(name);EditText p=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);p.setText(formatAmount(parseAmount(price)));addMoneyFormatter(p);LinearLayout box=column();pad(box,18,10);box.addView(n);box.addView(p);new AlertDialog.Builder(this).setTitle("ویرایش محصول").setView(box).setNegativeButton("انصراف",null).setNeutralButton("حذف محصول",(d,w)->new AlertDialog.Builder(this).setMessage("این محصول حذف شود؟").setNegativeButton("انصراف",null).setPositiveButton("حذف",(dd,ww)->{db.getWritableDatabase().delete("products","id=?",new String[]{String.valueOf(id)});toast("محصول حذف شد.");showPage("محصولات");}).show()).setPositiveButton("ذخیره تغییرات",(d,w)->{String productName=n.getText().toString().trim();if(productName.isEmpty()){toast("نام محصول الزامی است.");return;}ContentValues values=new ContentValues();values.put("name",productName);values.put("price",String.valueOf(parseAmount(p.getText().toString())));db.getWritableDatabase().update("products",values,"id=?",new String[]{String.valueOf(id)});toast("اطلاعات محصول اصلاح شد.");showPage("محصولات");}).show();}
    private long parseAmount(String value) {
        if (value == null) return 0;
        String s = value.replace(",", "").replace("٬", "").replace("٫", ".");
        s = s.replace('۰','0').replace('۱','1').replace('۲','2').replace('۳','3').replace('۴','4')
             .replace('۵','5').replace('۶','6').replace('۷','7').replace('۸','8').replace('۹','9')
             .replace('٠','0').replace('١','1').replace('٢','2').replace('٣','3').replace('٤','4')
             .replace('٥','5').replace('٦','6').replace('٧','7').replace('٨','8').replace('٩','9');
        s = s.replaceAll("[^0-9]", "");
        try { return s.isEmpty() ? 0 : Long.parseLong(s); } catch (Exception ex) { return 0; }
    }

    private String formatAmount(long value) {
        return String.format(Locale.US, "%,d", Math.max(0, value));
    }

    private void addMoneyFormatter(EditText edit) {
        edit.addTextChangedListener(new TextWatcher() {
            private boolean changing;
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) {}
            public void afterTextChanged(Editable e) {
                if (changing) return;
                changing = true;
                long amount = parseAmount(e.toString());
                String formatted = amount == 0 ? "" : formatAmount(amount);
                if (!formatted.equals(e.toString())) {
                    e.replace(0, e.length(), formatted);
                    edit.setSelection(edit.length());
                }
                changing = false;
            }
        });
    }

    private String jalaliToday() {
        Calendar cal = Calendar.getInstance();
        int gy = cal.get(Calendar.YEAR), gm = cal.get(Calendar.MONTH) + 1, gd = cal.get(Calendar.DAY_OF_MONTH);
        int[] gdm = {0,31,((gy%4==0&&gy%100!=0)||gy%400==0)?29:28,31,30,31,30,31,31,30,31,30,31};
        int gy2 = gy - 1600, gm2 = gm - 1, gd2 = gd - 1;
        long gdn = 365L*gy2 + (gy2+3)/4 - (gy2+99)/100 + (gy2+399)/400;
        for (int i=0;i<gm2;i++) gdn += gdm[i+1];
        gdn += gd2;
        long jdn = gdn - 79;
        long jnp = jdn / 12053;
        jdn %= 12053;
        int jy = 979 + (int)(33*jnp) + 4*(int)(jdn/1461);
        jdn %= 1461;
        if (jdn >= 366) { jy += (int)((jdn-1)/365); jdn = (jdn-1)%365; }
        int jm, jd;
        if (jdn < 186) { jm = 1 + (int)(jdn/31); jd = 1 + (int)(jdn%31); }
        else { jm = 7 + (int)((jdn-186)/30); jd = 1 + (int)((jdn-186)%30); }
        return String.format(Locale.US, "%04d/%02d/%02d", jy, jm, jd);
    }

    private void saleForm() {
        Cursor cc = db.getReadableDatabase().rawQuery("SELECT name FROM customers ORDER BY id DESC", null);
        String[] customers = new String[cc.getCount()];
        int ci=0; while(cc.moveToNext()) customers[ci++]=cc.getString(0); cc.close();
        Cursor pc = db.getReadableDatabase().rawQuery("SELECT name,price FROM products ORDER BY id DESC", null);
        String[] products = new String[pc.getCount()], prices = new String[pc.getCount()];
        int pi=0; while(pc.moveToNext()){products[pi]=pc.getString(0);prices[pi]=pc.getString(1);pi++;} pc.close();
        if (customers.length == 0 || products.length == 0) {
            new AlertDialog.Builder(this).setMessage("ابتدا حداقل یک مشتری و یک محصول ثبت کن.")
                .setPositiveButton("باشه",null).show(); return;
        }

        LinearLayout box=column(); pad(box,18,10);
        TextView cLabel=text("مشتری",13,INK,true); box.addView(cLabel,lp(-1,30));
        final int[] customerIndex={-1}, productIndex={-1};
        TextView customerPicker=searchableChoice("انتخاب مشتری",customers,index->customerIndex[0]=index); box.addView(customerPicker,lp(-1,48));

        EditText quantity=field("تعداد",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
        quantity.setText("1"); box.addView(quantity);
        EditText unitPrice=field("قیمت واحد (تومان)",InputType.TYPE_CLASS_NUMBER); box.addView(unitPrice); addMoneyFormatter(unitPrice);
        TextView pLabel=text("محصول",13,INK,true); box.addView(pLabel,lp(-1,30));
        TextView productPicker=searchableChoice("انتخاب محصول",products,index->{productIndex[0]=index; unitPrice.setText(prices[index]);});
        box.addView(productPicker,lp(-1,48));
        String[] discountTypes={"بدون تخفیف","تخفیف درصدی","تخفیف مبلغ ثابت"}; final int[] discountType={0};
        TextView discountPicker=searchableChoice("نوع تخفیف: بدون تخفیف",discountTypes,index->{discountType[0]=index;}); box.addView(discountPicker,lp(-1,48));
        EditText discount=field("مقدار تخفیف",InputType.TYPE_CLASS_NUMBER); box.addView(discount); addMoneyFormatter(discount);
        EditText invoiceDate=field("تاریخ فاکتور (شمسی: ۱۴۰۵/۰۱/۰۱)",InputType.TYPE_CLASS_DATETIME);
        invoiceDate.setText(jalaliToday()); box.addView(invoiceDate);
        TextView subtotal=text("مبلغ کل: ۰ تومان",14,INK,true); box.addView(subtotal,lp(-1,34));
        TextView discountAmount=text("مبلغ تخفیف: ۰ تومان",14,MUTED,false); box.addView(discountAmount,lp(-1,30));
        TextView finalAmount=text("مبلغ نهایی: ۰ تومان",17,RED,true); box.addView(finalAmount,lp(-1,38));

        Runnable calculate=()->{
            double qty=1; try{qty=Double.parseDouble(quantity.getText().toString().replace(',','.'));}catch(Exception ignored){}
            long price=parseAmount(unitPrice.getText().toString());
            long total=Math.max(0,Math.round(qty*price));
            long off=0; long d=parseAmount(discount.getText().toString());
            if(discountType[0]==1) off=Math.round(total*Math.min(100,d)/100.0);
            else if(discountType[0]==2) off=Math.min(total,d);
            subtotal.setText("مبلغ کل: "+formatAmount(total)+" تومان");
            discountAmount.setText("مبلغ تخفیف: "+formatAmount(off)+" تومان");
            finalAmount.setText("مبلغ نهایی: "+formatAmount(total-off)+" تومان");
        };
        discountPicker.setOnClickListener(v->showSearchablePicker("نوع تخفیف",discountTypes,index->{discountType[0]=index; discountPicker.setText("نوع تخفیف: "+discountTypes[index]+"  ▾"); discountPicker.setTextColor(INK); discount.setHint(index==1?"درصد تخفیف (۰ تا ۱۰۰)":"مقدار تخفیف"); calculate.run();}));
        productPicker.setOnClickListener(v->showSearchablePicker("انتخاب محصول",products,index->{productIndex[0]=index; productPicker.setText(products[index]+"  ▾"); productPicker.setTextColor(INK); unitPrice.setText(prices[index]); calculate.run();}));
        android.text.TextWatcher recalc=new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int st,int count,int after){}
            public void onTextChanged(CharSequence s,int st,int before,int count){calculate.run();}
            public void afterTextChanged(Editable e){}
        };
        quantity.addTextChangedListener(recalc); unitPrice.addTextChangedListener(recalc); discount.addTextChangedListener(recalc);

        calculate.run();

        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("ثبت فروش آزمایشی").setView(box)
            .setNegativeButton("انصراف",null).setPositiveButton("ثبت فروش",null).create();
        dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{
            int selectedCustomer=customerIndex[0], selectedProduct=productIndex[0];
            if(selectedCustomer<0||selectedProduct<0){toast("مشتری و محصول را انتخاب کن.");return;}
            long price=parseAmount(unitPrice.getText().toString());
            double qty=1; try{qty=Double.parseDouble(quantity.getText().toString());}catch(Exception ignored){}
            if(qty<=0||price<=0){toast("تعداد و قیمت واحد باید بیشتر از صفر باشند.");return;}
            long total=Math.round(qty*price), d=parseAmount(discount.getText().toString()), off=0;
            if(discountType[0]==1) off=Math.round(total*Math.min(100,d)/100.0);
            else if(discountType[0]==2) off=Math.min(total,d);
            String date=invoiceDate.getText().toString().trim();
            if(date.isEmpty()){toast("تاریخ فاکتور را وارد کن.");return;}
            ContentValues x=new ContentValues();
            x.put("customer",customers[selectedCustomer]); x.put("product",products[selectedProduct]);
            x.put("quantity",String.valueOf(qty)); x.put("unit_price",String.valueOf(price));
            x.put("subtotal",String.valueOf(total)); x.put("discount_type",String.valueOf(discountType[0]));
            x.put("discount_value",String.valueOf(d)); x.put("amount",String.valueOf(total-off));
            x.put("created",date); x.put("invoice_date",date);
            db.getWritableDatabase().insert("sales",null,x);
            toast("فروش آزمایشی ثبت شد."); dlg.dismiss(); showPage(current);
        }));
        dlg.show();
    }
    private void requestForm(){
        String[] customers=db.names("customers"), products=db.names("products");
        if(customers.length==0||products.length==0){new AlertDialog.Builder(this).setMessage("ابتدا مشتری و محصول را ثبت کن.").setPositiveButton("باشه",null).show();return;}
        LinearLayout box=column(); pad(box,18,10); final int[] ci={-1},pi={-1};
        box.addView(text("نام مشتری",13,INK,true),lp(-1,30)); TextView cp=searchableChoice("انتخاب و جست‌وجوی مشتری",customers,i->ci[0]=i); box.addView(cp,lp(-1,48));
        box.addView(text("نام محصول",13,INK,true),lp(-1,30)); TextView pp=searchableChoice("انتخاب و جست‌وجوی محصول",products,i->pi[0]=i); box.addView(pp,lp(-1,48));
        EditText d=field("شناسه یا نام سیستم",InputType.TYPE_CLASS_TEXT); box.addView(d);
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("درخواست مجوز آزمایشی").setView(box).setNegativeButton("انصراف",null).setPositiveButton("ثبت درخواست",null).create();
        dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{if(ci[0]<0||pi[0]<0){toast("مشتری و محصول را انتخاب کن.");return;} ContentValues x=new ContentValues();x.put("customer",customers[ci[0]]);x.put("product",products[pi[0]]);x.put("device",d.getText().toString().trim());x.put("status","در انتظار بررسی — آزمایشی");db.getWritableDatabase().insert("requests",null,x);toast("درخواست آزمایشی ثبت شد.");dlg.dismiss();showPage("مجوزها");})); dlg.show();
    }
    private void securitySettings(){boolean enabled=securityPrefs().getBoolean("biometric_enabled",false);String status=enabled?"فعال":"غیرفعال";new AlertDialog.Builder(this).setTitle("امنیت و ورود").setMessage("رمز عبور برنامه فعال است.\nورود بیومتریک: "+status).setPositiveButton(enabled?"غیرفعال‌کردن اثر انگشت":"فعال‌کردن اثر انگشت",(d,w)->{if(enabled){securityPrefs().edit().putBoolean("biometric_enabled",false).apply();toast("ورود بیومتریک غیرفعال شد.");}else if(Build.VERSION.SDK_INT>=28){securityPrefs().edit().putBoolean("biometric_enabled",true).apply();startBiometricLogin();}else toast("این نسخه اندروید از ورود بیومتریک داخلی پشتیبانی نمی‌کند.");}).setNeutralButton("تغییر رمز عبور",(d,w)->changePassword()).setNegativeButton("بستن",null).show();}
    private void changePassword(){LinearLayout box=column();pad(box,18,10);EditText old=field("رمز فعلی",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD),next=field("رمز جدید",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);box.addView(old);box.addView(next);AlertDialog dlg=new AlertDialog.Builder(this).setTitle("تغییر رمز عبور").setView(box).setNegativeButton("انصراف",null).setPositiveButton("ذخیره",null).create();dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{SharedPreferences p=securityPrefs();if(!passwordHash(p.getString("password_salt",""),old.getText().toString()).equals(p.getString("password_hash",""))){old.setError("رمز فعلی اشتباه است.");return;}if(next.getText().length()<4){next.setError("حداقل ۴ نویسه وارد کن.");return;}String salt=UUID.randomUUID().toString();p.edit().putString("password_salt",salt).putString("password_hash",passwordHash(salt,next.getText().toString())).apply();dlg.dismiss();toast("رمز عبور تغییر کرد.");}));dlg.show();}
    private void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    private class DB extends SQLiteOpenHelper { DB(){super(MainActivity.this,"nosa_license_manager.db",null,2);} public void onCreate(SQLiteDatabase d){d.execSQL("CREATE TABLE customers(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,phone TEXT NOT NULL,email TEXT,address TEXT)");d.execSQL("CREATE TABLE products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,price TEXT)");d.execSQL("CREATE TABLE sales(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,product TEXT,amount TEXT,created TEXT,quantity TEXT,unit_price TEXT,subtotal TEXT,discount_type TEXT,discount_value TEXT,invoice_date TEXT)");d.execSQL("CREATE TABLE requests(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,product TEXT,device TEXT,status TEXT)");} public void onUpgrade(SQLiteDatabase d,int o,int n){if(o<2){d.execSQL("ALTER TABLE sales ADD COLUMN quantity TEXT");d.execSQL("ALTER TABLE sales ADD COLUMN unit_price TEXT");d.execSQL("ALTER TABLE sales ADD COLUMN subtotal TEXT");d.execSQL("ALTER TABLE sales ADD COLUMN discount_type TEXT");d.execSQL("ALTER TABLE sales ADD COLUMN discount_value TEXT");d.execSQL("ALTER TABLE sales ADD COLUMN invoice_date TEXT");}} String count(String table){Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*) FROM "+table,null);c.moveToFirst();String s=c.getString(0);c.close();return s;} String[] names(String table){Cursor c=getReadableDatabase().rawQuery("SELECT name FROM "+table+" ORDER BY id DESC",null);String[] a=new String[c.getCount()];int i=0;while(c.moveToNext())a[i++]=c.getString(0);c.close();return a;} }
}

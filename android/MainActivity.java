package com.ganeshmogalapalli.offerlens;

import android.app.*;
import android.content.*;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;

public class MainActivity extends Activity {
    private static final String HOME = "https://offerlens-ai.streamlit.app/";
    private WebView web;
    private ValueCallback<Uri[]> pending;
    private LinearLayout cover;
    private TextView message;
    private Button retry;
    private boolean failed;

    private boolean trusted(Uri u) {
        return "https".equals(u.getScheme()) && (u.getPort()==-1 || u.getPort()==443)
            && ("offerlens-ai.streamlit.app".equals(u.getHost()) || "share.streamlit.io".equals(u.getHost()));
    }

    private boolean reportUrl(Uri uri) {
        String path = uri.getPath();
        return trusted(uri) && path != null && path.startsWith("/media/")
            && path.endsWith(".txt");
    }
    private void openHome() {
        failed=false;
        cover.setVisibility(View.VISIBLE);
        message.setText("Checking your connection…");
        retry.setVisibility(View.GONE);
        web.loadUrl(HOME);
    }
    private void problem() {
        failed=true;
        cover.setVisibility(View.VISIBLE);
        message.setText("Couldn’t reach OfferLens. Check your internet connection and try again.");
        retry.setVisibility(View.VISIBLE);
    }
    private void notice(String text) {
        Toast.makeText(this,text,Toast.LENGTH_LONG).show();
    }
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        FrameLayout root=new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(16,47,66));
        root.setOnApplyWindowInsetsListener((v,i)->{
            v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),
                         i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());
            return i.consumeSystemWindowInsets();
        });
        web=new WebView(this);
        root.addView(web);
        cover=new LinearLayout(this);
        cover.setOrientation(LinearLayout.VERTICAL);
        cover.setGravity(Gravity.CENTER);
        cover.setPadding(48,48,48,48);
        cover.setBackgroundColor(Color.rgb(16,47,66));
        cover.setClickable(true);
        ImageView icon=new ImageView(this);
        icon.setImageResource(getApplicationInfo().icon);
        cover.addView(icon);
        TextView title=new TextView(this);
        title.setText("OfferLens");
        title.setTextSize(32);
        title.setTextColor(Color.WHITE);
        cover.addView(title);
        message=new TextView(this);
        message.setTextColor(Color.rgb(146,242,208));
        message.setGravity(Gravity.CENTER);
        message.setPadding(0,24,0,36);
        cover.addView(message);
        retry=new Button(this);
        retry.setText("Try again");
        retry.setOnClickListener(v->openHome());
        cover.addView(retry);
        root.addView(cover);
        setContentView(root);
        WebSettings settings=web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web,true);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest req){
                Uri uri=req.getUrl();
                if (!req.isForMainFrame() || trusted(uri)) return false;
                if ("https".equals(uri.getScheme()) && req.hasGesture()) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW,uri)); }
                    catch(ActivityNotFoundException e){ notice("No browser available."); }
                }
                return true;
            }
            @Override public void onReceivedError(WebView view,WebResourceRequest req,WebResourceError e){
                if(req.isForMainFrame()) problem();
            }
            @Override public void onReceivedHttpError(WebView view,WebResourceRequest req,WebResourceResponse res){
                if(req.isForMainFrame()) problem();
            }
            @Override public void onPageFinished(WebView view,String url){
                if(!failed) cover.setVisibility(View.GONE);
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView view,ValueCallback<Uri[]> callback,FileChooserParams params){
                if(pending!=null) pending.onReceiveValue(null);
                pending=callback;
                Intent choose=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE);
                choose.setType("*/*");
                choose.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"application/pdf","image/png","image/jpeg"});
                try { startActivityForResult(choose,11); }
                catch(ActivityNotFoundException e){
                    pending=null;
                    callback.onReceiveValue(null);
                    notice("No file picker is available on this device.");
                }
                return true;
            }
        });
        web.setDownloadListener((url,agent,disposition,mime,length)->{
            Uri uri=Uri.parse(url);
            if(!reportUrl(uri)){ notice("This download format is unsupported. Open the website to save it."); return; }
            try {
                String filename="OfferLens-"+System.currentTimeMillis()+".txt";
                DownloadManager.Request req=new DownloadManager.Request(uri)
                    .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS,filename)
                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                    .setMimeType("text/plain");
                String cookies=CookieManager.getInstance().getCookie(url);
                if(cookies!=null) req.addRequestHeader("Cookie",cookies);
                if(agent!=null && !agent.isEmpty()) req.addRequestHeader("User-Agent",agent);
                getSystemService(DownloadManager.class).enqueue(req);
                notice("Saving report to Downloads");
            } catch(RuntimeException e){ notice("Couldn’t save the report."); }
        });
        openHome();
    }
    @Override protected void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);
        if(code==11 && pending!=null){
            Uri u=result==RESULT_OK && data!=null ? data.getData() : null;
            pending.onReceiveValue(u!=null && "content".equals(u.getScheme()) ? new Uri[]{u} : null);
            pending=null;
        }
    }
    @Override public void onBackPressed(){
        if(web.canGoBack()) web.goBack(); else finish();
    }
    @Override protected void onDestroy(){
        if(pending!=null) pending.onReceiveValue(null);
        web.destroy();
        super.onDestroy();
    }
}

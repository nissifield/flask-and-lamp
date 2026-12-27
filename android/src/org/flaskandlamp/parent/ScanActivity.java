package org.flaskandlamp.parent;

import android.app.Activity;
import android.content.Intent;
import android.hardware.Camera;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;
import java.io.IOException;

@SuppressWarnings("deprecation")
public final class ScanActivity extends Activity implements SurfaceHolder.Callback,Camera.PreviewCallback {
    private Camera camera;
    private final QRCodeReader reader=new QRCodeReader();

    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        SurfaceView preview=new SurfaceView(this);
        preview.getHolder().addCallback(this);
        setContentView(preview);
        TextView caption=new TextView(this);
        caption.setText("Center the invitation QR code in the camera");
        caption.setTextSize(17);
        caption.setGravity(Gravity.CENTER);
        caption.setTextColor(0xffffffff);
        caption.setBackgroundColor(0xdd194d40);
        caption.setPadding(32,72,32,36);
        addContentView(caption,new FrameLayout.LayoutParams(-1,-2,Gravity.TOP));
    }
    @Override public void surfaceCreated(SurfaceHolder surface){
        try{
            camera=Camera.open();
            Camera.Parameters p=camera.getParameters();
            if(p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))
                p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
            camera.setParameters(p);
            camera.setDisplayOrientation(90);
            camera.setPreviewDisplay(surface);
            camera.setPreviewCallback(this);
            camera.startPreview();
        }catch(RuntimeException|IOException err){
            Toast.makeText(this,"Camera unavailable. Paste the invitation instead.",Toast.LENGTH_LONG).show();
            release();
            finish();
        }
    }
    @Override public void surfaceChanged(SurfaceHolder h,int fmt,int width,int height){}
    @Override public void surfaceDestroyed(SurfaceHolder surface){release();}
    private void release(){
        if(camera!=null){
            camera.setPreviewCallback(null);
            camera.release();
            camera=null;
        }
    }
    @Override protected void onPause(){release();if(!isFinishing())finish();super.onPause();}
    @Override public void onPreviewFrame(byte[] bytes,Camera c){
        if(camera==null || bytes==null)return;
        Camera.Size size=c.getParameters().getPreviewSize();
        PlanarYUVLuminanceSource source=new PlanarYUVLuminanceSource(bytes,size.width,size.height,0,0,size.width,size.height,false);
        try{
            String code;
            try {code=reader.decode(new BinaryBitmap(new HybridBinarizer(source))).getText();}
            catch(ReaderException miss){
                reader.reset();
                code=reader.decode(new BinaryBitmap(new HybridBinarizer(source.invert()))).getText();
            }
            if(code.startsWith("FL1:")&&code.length()<200){
                setResult(RESULT_OK,new Intent().putExtra("invite",code));
                release();finish();
            }
        }catch(ReaderException ignored){}
        finally{reader.reset();}
    }
}

package local.camry.paneltrace;
import android.content.*;
import java.io.*;
public final class Events extends BroadcastReceiver {
    static void record(Context c, String text) {
        File file = new File(c.getFilesDir(), "events");
        try (FileOutputStream stream = new FileOutputStream(file, file.length() < 524288)) {
            stream.write((android.os.SystemClock.elapsedRealtime()+" "+text+"\n").getBytes("UTF-8"));
        } catch(IOException e) { android.util.Log.e("PanelTrace","write",e); }
    }
    public void onReceive(Context c, Intent i) {
        if ("cn.manstep.phonemirrorBox.AUTO_BOX_MODE_CHANGE_EVT".equals(i.getAction())) {
            int mode = i.getIntExtra("cn.manstep.phonemirrorBox.AUTO_BOX_MODE_CHANGE_DATA", -1);
            if (mode == 2 || mode == 5) {
                try (BufferedReader r = new BufferedReader(new FileReader("/proc/sys/kernel/random/boot_id"))) {
                    String boot = r.readLine();
                    File tmp = new File(c.getFilesDir(), "panel-state.tmp");
                    try (FileOutputStream stream = new FileOutputStream(tmp)) {
                        stream.write((boot + " " + mode + "\n").getBytes("UTF-8"));
                    }
                    if (!tmp.renameTo(new File(c.getFilesDir(), "panel-state"))) throw new IOException("rename");
                } catch (IOException e) { android.util.Log.e("PanelTrace","state",e); }
            }
        }
        StringBuilder text = new StringBuilder(String.valueOf(i.getAction()));
        for(String k : new String[]{"WPARAM","LPARAM","cn.manstep.phonemirrorBox.AUTO_BOX_MODE_CHANGE_DATA"})
            if(i.hasExtra(k)) text.append(" ").append(k).append("=").append(i.getIntExtra(k,-1));
        record(c,text.toString());
    }
}

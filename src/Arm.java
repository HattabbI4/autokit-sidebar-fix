package local.camry.paneltrace;
public final class Arm extends android.app.Activity {
    public void onCreate(android.os.Bundle b) {
        super.onCreate(b);
        Events.record(this, "START");
        finish();
    }
}

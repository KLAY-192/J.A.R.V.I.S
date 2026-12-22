package com.jarvis.blueedition;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(DeviceVaultPlugin.class);
        super.onCreate(savedInstanceState);
    }
}

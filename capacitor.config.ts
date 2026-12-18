import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.jarvis.blueedition',
  appName: 'JARVIS Blue Edition',
  webDir: 'dist',
  android: { allowMixedContent: true },
};

export default config;

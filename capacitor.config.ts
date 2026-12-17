import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.oyoyouthcreativehub.ibadananthem',
  appName: 'Ibadan Anthem',
  webDir: 'site',
  bundledWebRuntime: false,
  server: {
    androidScheme: 'https'
  }
};

export default config;

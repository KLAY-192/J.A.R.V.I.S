import { registerPlugin } from '@capacitor/core';

interface DeviceVaultPlugin {
  set(options: { key: string; value: string }): Promise<void>;
  get(options: { key: string }): Promise<{ value: string | null }>;
  remove(options: { key: string }): Promise<void>;
}

const vault = registerPlugin<DeviceVaultPlugin>('DeviceVault');

export async function vaultSet(key: string, value: string): Promise<void> {
  await vault.set({ key, value });
}

export async function vaultGet(key: string): Promise<string | null> {
  const result = await vault.get({ key });
  return result.value;
}

export async function vaultRemove(key: string): Promise<void> {
  await vault.remove({ key });
}

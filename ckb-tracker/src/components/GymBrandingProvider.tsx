'use client';

import { useEffect } from 'react';
import { usePathname } from 'next/navigation';

import { useAuth } from '@/hooks/useAuth';
import { gymSettingsApi } from '@/lib/api';

const DEFAULTS = {
  primary: '#111827',
  secondary: '#374151',
  accent: '#f59e0b',
  background: '#f8fafc',
  foreground: '#111827',
};

export function GymBrandingProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const pathname = usePathname();

  useEffect(() => {
    const root = document.documentElement;
    const clearBranding = () => {
      root.style.removeProperty('--primary');
      root.style.removeProperty('--primary-container');
      root.style.removeProperty('--color-primary');
      root.style.removeProperty('--color-primary-container');
      root.style.removeProperty('--color-secondary');
      root.style.removeProperty('--color-background');
      root.style.removeProperty('--color-on-surface');
      root.style.removeProperty('--secondary');
      root.style.removeProperty('--background');
      root.style.removeProperty('--foreground');
      root.style.removeProperty('--gym-primary');
      root.style.removeProperty('--gym-secondary');
      root.style.removeProperty('--gym-accent');
      root.style.removeProperty('--gym-background');
      root.style.removeProperty('--gym-foreground');
    };

    // The locked kiosk remains on fixed CKB branding.
    if (!user || pathname === '/') {
      clearBranding();
      return;
    }

    let cancelled = false;
    gymSettingsApi.getBranding().then((branding) => {
      if (cancelled || !branding.enabled) {
        if (!cancelled) clearBranding();
        return;
      }
      root.style.setProperty('--gym-primary', branding.primary_color || DEFAULTS.primary);
      root.style.setProperty('--gym-secondary', branding.secondary_color || DEFAULTS.secondary);
      root.style.setProperty('--gym-accent', branding.accent_color || DEFAULTS.accent);
      root.style.setProperty('--gym-background', branding.background_color || DEFAULTS.background);
      root.style.setProperty('--gym-foreground', branding.foreground_color || DEFAULTS.foreground);
      root.style.setProperty('--primary', branding.primary_color || DEFAULTS.primary);
      root.style.setProperty('--primary-container', branding.primary_color || DEFAULTS.primary);
      root.style.setProperty('--color-primary', branding.primary_color || DEFAULTS.primary);
      root.style.setProperty('--color-primary-container', branding.primary_color || DEFAULTS.primary);
      root.style.setProperty('--color-secondary', branding.secondary_color || DEFAULTS.secondary);
      root.style.setProperty('--color-background', branding.background_color || DEFAULTS.background);
      root.style.setProperty('--color-on-surface', branding.foreground_color || DEFAULTS.foreground);
      root.style.setProperty('--secondary', branding.secondary_color || DEFAULTS.secondary);
      root.style.setProperty('--background', branding.background_color || DEFAULTS.background);
      root.style.setProperty('--foreground', branding.foreground_color || DEFAULTS.foreground);
    }).catch(() => {
      if (!cancelled) clearBranding();
    });

    return () => {
      cancelled = true;
      clearBranding();
    };
  }, [pathname, user]);

  return children;
}

import type { NextConfig } from "next";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const useApiProxy = process.env.NEXT_PUBLIC_API_PROXY === 'true';

const isDev = process.env.NODE_ENV === 'development';

const cspHeader = `
  default-src 'self';
  script-src 'self'${isDev ? " 'unsafe-inline' 'unsafe-eval'" : " 'unsafe-inline'"};
  style-src 'self' 'unsafe-inline' https://fonts.googleapis.com;
  img-src 'self' data: blob: ${apiUrl};
  font-src 'self' data: https://fonts.gstatic.com;
  connect-src 'self'${useApiProxy ? '' : ` ${apiUrl}`};
  frame-ancestors 'none';
  form-action 'self';
  base-uri 'self';
`;

const nextConfig: NextConfig = {
  // API routers use both slash and no-slash root paths; let the rewrite handle
  // either form instead of redirecting a credentialed request to Render.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    if (!useApiProxy) return { beforeFiles: [] };

    const apiRoutes = [
      'auth',
      'attendance',
      'classes',
      'class-instances',
      'class-teacher-rosters',
      'class-types',
      'comments',
      'curricula',
      'dashboard',
      'database',
      'feedback',
      'gym-locations',
      'gym-settings',
      'lessons',
      'news',
      'points-adjustments',
      'rank-tiers',
      'roles',
      'terms',
      'themes',
      'users',
      'uploads',
    ];

    const kioskApiRoutes = [
      'unlock',
      'lock',
      'verify-user-pin',
      'verify-pin-for-user',
      'verify-pin',
      'update-pin',
      'setup',
    ];

    const rewrites = [
      {
        source: '/terms/term-targets',
        destination: `${apiUrl}/terms/term-targets/`,
      },
      {
        source: '/terms/term-targets/',
        destination: `${apiUrl}/terms/term-targets/`,
      },
      ...apiRoutes.flatMap((route) => [
        {
          source: `/${route}`,
          destination: `${apiUrl}/${route}/`,
        },
        {
          source: `/${route}/:path*`,
          destination: `${apiUrl}/${route}/:path*`,
        },
      ]),
    ];

    rewrites.push(
      {
        source: '/admin/invites',
        destination: `${apiUrl}/admin/invites`,
      },
      {
        source: '/admin/invites/:path*',
        destination: `${apiUrl}/admin/invites/:path*`,
      },
      {
        source: '/admin/membership-requests',
        destination: `${apiUrl}/admin/membership-requests`,
      },
      {
        source: '/admin/membership-requests/:path*',
        destination: `${apiUrl}/admin/membership-requests/:path*`,
      },
      {
        source: '/admin/test-email',
        destination: `${apiUrl}/admin/test-email`,
      },
      {
        source: '/admin/users/:path*',
        destination: `${apiUrl}/admin/users/:path*`,
      },
      ...kioskApiRoutes.map((route) => ({
        source: `/kiosk/${route}`,
        destination: `${apiUrl}/kiosk/${route}`,
      })),
    );

    return { beforeFiles: rewrites };
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          {
            key: 'X-Content-Type-Options',
            value: 'nosniff',
          },
          {
            key: 'X-Frame-Options',
            value: 'DENY',
          },
          {
            key: 'X-XSS-Protection',
            value: '1; mode=block',
          },
          {
            key: 'Referrer-Policy',
            value: 'strict-origin-when-cross-origin',
          },
          {
            key: 'Content-Security-Policy',
            value: cspHeader.replace(/\s{2,}/g, ' ').trim(),
          },
        ],
      },
    ];
  },
};

export default nextConfig;

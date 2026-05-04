/**
 * Transparent proxy to the backend API.
 * Lets browser clients call /api/proxy/<backend-path> without CORS issues and
 * without needing NEXT_PUBLIC_API_URL baked in at Docker build time.
 * Auth is enforced by middleware (401 for unauthenticated callers).
 */
import { NextRequest, NextResponse } from 'next/server';
import { auth } from '@/auth';

const API_URL = process.env.API_URL || 'http://localhost:8000';

// Paths that require the admin role (beyond basic authentication).
const ADMIN_ONLY_RULES: { method: string; prefix: string }[] = [
  { method: 'POST',   prefix: '/api/v1/settings/allowed-emails' },
  { method: 'DELETE', prefix: '/api/v1/settings/allowed-emails' },
];

async function proxy(
  req: NextRequest,
  params: Promise<{ path: string[] }>,
): Promise<NextResponse> {
  const { path: segments } = await params;
  const backendPath = '/' + segments.join('/');
  const targetUrl = `${API_URL}${backendPath}${req.nextUrl.search}`;

  const needsAdmin = ADMIN_ONLY_RULES.some(
    (r) => req.method === r.method && backendPath.startsWith(r.prefix),
  );
  if (needsAdmin) {
    const session = await auth();
    const isAdmin = (session?.user as { isAdmin?: boolean } | undefined)?.isAdmin ?? false;
    if (!isAdmin) {
      return NextResponse.json({ detail: 'Admin access required' }, { status: 403 });
    }
  }

  const init: RequestInit = { method: req.method };

  const contentType = req.headers.get('content-type');
  if (contentType) init.headers = { 'content-type': contentType };

  if (req.method !== 'GET' && req.method !== 'HEAD') {
    init.body = await req.text();
  }

  const upstream = await fetch(targetUrl, init);
  const body = await upstream.text();

  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      'content-type': upstream.headers.get('content-type') ?? 'application/json',
    },
  });
}

type Ctx = { params: Promise<{ path: string[] }> };

export async function GET(req: NextRequest, { params }: Ctx) {
  return proxy(req, params);
}
export async function POST(req: NextRequest, { params }: Ctx) {
  return proxy(req, params);
}
export async function PUT(req: NextRequest, { params }: Ctx) {
  return proxy(req, params);
}
export async function DELETE(req: NextRequest, { params }: Ctx) {
  return proxy(req, params);
}
export async function PATCH(req: NextRequest, { params }: Ctx) {
  return proxy(req, params);
}

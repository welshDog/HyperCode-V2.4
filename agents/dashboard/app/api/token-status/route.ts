import { NextResponse } from 'next/server'
import { serviceAuthHeader } from '@/lib/server-auth'
import { tokenExpiry } from '@/lib/tokenExpiry'

export const dynamic = 'force-dynamic'

// Expiry date of the service token this process is really using (server-auth caches it), never the token.
export async function GET() {
  const status = tokenExpiry(serviceAuthHeader().replace(/^Bearer /, ''))
  return NextResponse.json(status, { headers: { 'Cache-Control': 'no-store' } })
}

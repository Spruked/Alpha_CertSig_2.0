import type { Metadata } from 'next'
export const metadata: Metadata = {
  title: 'Alpha CertSig Elite | Clear, considered records',
  description: 'Local-first certificate and evidence infrastructure for clear, accountable issuance.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}

import type { Metadata } from 'next'
export const metadata: Metadata = {
  title: 'Alpha CertSig Elite | Licensed Sovereign Mint Infrastructure',
  description: 'Explore proposed self-hosted mint engine licensing, certificate assurance, evidence custody and governed digital object issuance. Informational preview.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}

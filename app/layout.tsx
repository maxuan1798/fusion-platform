import type React from "react"
import { Geist, Geist_Mono } from "next/font/google"
import { ThemeProvider } from "@/components/providers/theme-provider"
import { LanguageProvider } from "@/components/providers/language-provider"
import { AntdProvider } from "@/components/providers/antd-provider"
import { AuthProvider } from "@/components/providers/auth-provider"
import "./globals.css"

const geistSans = Geist({
  subsets: ["latin"],
  variable: "--font-geist-sans",
})

const geistMono = Geist_Mono({
  subsets: ["latin"],
  variable: "--font-geist-mono",
})

export const metadata = {
  title: "MoM Platform - Model Merge Platform",
  description: "Enterprise AI Model Fusion Optimization Platform",
    generator: 'v0.app'
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN" className={`${geistSans.variable} ${geistMono.variable}`}>
      <body className="font-sans antialiased">
        <ThemeProvider>
          <LanguageProvider>
            <AntdProvider>
              <AuthProvider>{children}</AuthProvider>
            </AntdProvider>
          </LanguageProvider>
        </ThemeProvider>
      </body>
    </html>
  )
}

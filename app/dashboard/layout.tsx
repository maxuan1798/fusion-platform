"use client"

import type React from "react"

import { Layout } from "antd"
import { Sidebar } from "@/components/layout/sidebar"
import { Header } from "@/components/layout/header"
import { ProtectedRoute } from "@/components/auth/protected-route"

const { Content } = Layout

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <ProtectedRoute>
      <Layout className="min-h-screen">
        <Sidebar />
        <Layout>
          <Header />
          <Content className="m-6">{children}</Content>
        </Layout>
      </Layout>
    </ProtectedRoute>
  )
}

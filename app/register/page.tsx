'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Form, Input, Button, App } from 'antd'
import { Mail, User, Lock, Eye, EyeOff } from 'lucide-react'
import { apiClient, type RegisterRequest } from '@/lib/api'
import { useTheme } from '@/components/providers/theme-provider'

export default function RegisterPage() {
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const router = useRouter()
  const { theme } = useTheme()
  const { message } = App.useApp()

  const onFinish = async (values: RegisterRequest) => {
    setLoading(true)
    try {
      const response = await apiClient.register({
        email: values.email,
        username: values.username,
        password: values.password,
        full_name: values.full_name,
      })

      if (response.success) {
        message.success('注册成功！请登录您的账号')

        // 跳转到登录页面
        setTimeout(() => {
          router.push('/login')
          setLoading(false)
        }, 1500)
      } else {
        message.error(response.message || '注册失败')
        setLoading(false)
      }
    } catch (error) {
      const err = error as { message: string; status: number }
      message.error(err.message || '注册失败，请稍后重试')
      setLoading(false)
    }
  }

  const isDark = theme === 'dark'

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden">
      {/* Animated gradient background */}
      <div className="absolute inset-0 -z-10">
        {isDark ? (
          <>
            {/* Dark theme gradient */}
            <div className="absolute inset-0 bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900" />
            <div className="absolute top-0 -left-4 w-72 h-72 bg-purple-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob" />
            <div className="absolute top-0 -right-4 w-72 h-72 bg-indigo-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-2000" />
            <div className="absolute -bottom-8 left-20 w-72 h-72 bg-blue-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-4000" />
          </>
        ) : (
          <>
            {/* Light theme gradient */}
            <div className="absolute inset-0 bg-gradient-to-br from-blue-50 via-purple-50 to-pink-50" />
            <div className="absolute top-0 -left-4 w-72 h-72 bg-purple-300 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob" />
            <div className="absolute top-0 -right-4 w-72 h-72 bg-indigo-300 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-2000" />
            <div className="absolute -bottom-8 left-20 w-72 h-72 bg-pink-300 rounded-full mix-blend-multiply filter blur-xl opacity-70 animate-blob animation-delay-4000" />
          </>
        )}
      </div>

      {/* Grid pattern overlay */}
      <div className="absolute inset-0 -z-10">
        <div
          className="absolute inset-0"
          style={{
            backgroundImage: isDark
              ? 'linear-gradient(rgba(139, 92, 246, 0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(139, 92, 246, 0.1) 1px, transparent 1px)'
              : 'linear-gradient(rgba(139, 92, 246, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(139, 92, 246, 0.05) 1px, transparent 1px)',
            backgroundSize: '50px 50px',
          }}
        />
      </div>

      {/* Register card */}
      <div className="relative w-full max-w-md px-6">
        <div
          className={`
            backdrop-blur-xl rounded-2xl shadow-2xl p-8
            ${isDark
              ? 'bg-slate-900/40 border border-slate-700/50'
              : 'bg-white/60 border border-white/20'
            }
          `}
        >
          {/* Logo and title */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-purple-500 to-indigo-600 mb-4 shadow-lg">
              <svg
                className="w-10 h-10 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 10V3L4 14h7v7l9-11h-7z"
                />
              </svg>
            </div>
            <h1 className={`text-3xl font-bold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
              创建账号
            </h1>
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              加入模型融合平台
            </p>
          </div>

          {/* Register form */}
          <Form
            name="register"
            onFinish={onFinish}
            autoComplete="off"
            layout="vertical"
            requiredMark={false}
          >
            <Form.Item
              name="email"
              rules={[
                { required: true, message: '请输入邮箱地址' },
                { type: 'email', message: '请输入有效的邮箱地址' },
              ]}
            >
              <div className="relative">
                <Mail className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} />
                <Input
                  placeholder="邮箱地址"
                  size="large"
                  className={`pl-11 h-12 rounded-xl ${
                    isDark
                      ? 'bg-slate-800/50 border-slate-600 text-white placeholder:text-gray-500'
                      : 'bg-white/80 border-gray-200 text-gray-900 placeholder:text-gray-400'
                  }`}
                />
              </div>
            </Form.Item>

            <Form.Item
              name="username"
              rules={[
                { required: true, message: '请输入用户名' },
                { min: 3, message: '用户名至少3个字符' },
                { max: 20, message: '用户名最多20个字符' },
                { pattern: /^[a-zA-Z0-9_]+$/, message: '用户名只能包含字母、数字和下划线' },
              ]}
            >
              <div className="relative">
                <User className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} />
                <Input
                  placeholder="用户名"
                  size="large"
                  className={`pl-11 h-12 rounded-xl ${
                    isDark
                      ? 'bg-slate-800/50 border-slate-600 text-white placeholder:text-gray-500'
                      : 'bg-white/80 border-gray-200 text-gray-900 placeholder:text-gray-400'
                  }`}
                />
              </div>
            </Form.Item>

            <Form.Item
              name="full_name"
              rules={[
                { max: 50, message: '姓名最多50个字符' },
              ]}
            >
              <div className="relative">
                <User className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} />
                <Input
                  placeholder="姓名（可选）"
                  size="large"
                  className={`pl-11 h-12 rounded-xl ${
                    isDark
                      ? 'bg-slate-800/50 border-slate-600 text-white placeholder:text-gray-500'
                      : 'bg-white/80 border-gray-200 text-gray-900 placeholder:text-gray-400'
                  }`}
                />
              </div>
            </Form.Item>

            <Form.Item
              name="password"
              rules={[
                { required: true, message: '请输入密码' },
                { min: 6, message: '密码至少6个字符' },
              ]}
            >
              <div className="relative">
                <Lock className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} />
                <Input
                  type={showPassword ? 'text' : 'password'}
                  placeholder="密码"
                  size="large"
                  className={`pl-11 pr-11 h-12 rounded-xl ${
                    isDark
                      ? 'bg-slate-800/50 border-slate-600 text-white placeholder:text-gray-500'
                      : 'bg-white/80 border-gray-200 text-gray-900 placeholder:text-gray-400'
                  }`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className={`absolute right-3 top-1/2 -translate-y-1/2 ${isDark ? 'text-gray-400 hover:text-gray-300' : 'text-gray-500 hover:text-gray-700'}`}
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
            </Form.Item>

            <Form.Item
              name="confirmPassword"
              dependencies={['password']}
              rules={[
                { required: true, message: '请确认密码' },
                ({ getFieldValue }) => ({
                  validator(_, value) {
                    if (!value || getFieldValue('password') === value) {
                      return Promise.resolve()
                    }
                    return Promise.reject(new Error('两次输入的密码不一致'))
                  },
                }),
              ]}
            >
              <div className="relative">
                <Lock className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} />
                <Input
                  type="password"
                  placeholder="确认密码"
                  size="large"
                  className={`pl-11 h-12 rounded-xl ${
                    isDark
                      ? 'bg-slate-800/50 border-slate-600 text-white placeholder:text-gray-500'
                      : 'bg-white/80 border-gray-200 text-gray-900 placeholder:text-gray-400'
                  }`}
                />
              </div>
            </Form.Item>

            <Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                size="large"
                className="w-full h-12 rounded-xl bg-gradient-to-r from-purple-500 to-indigo-600 border-0 text-white font-semibold shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-[1.02]"
              >
                {loading ? '注册中...' : '注册'}
              </Button>
            </Form.Item>
          </Form>

          {/* Footer */}
          <div className="mt-6 text-center">
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              已有账号？{' '}
              <a
                href="/login"
                className={`font-semibold ${isDark ? 'text-purple-400 hover:text-purple-300' : 'text-purple-600 hover:text-purple-700'}`}
              >
                立即登录
              </a>
            </p>
          </div>
        </div>

        {/* Decorative elements */}
        <div className="absolute -top-4 -right-4 w-24 h-24 bg-gradient-to-br from-purple-500 to-indigo-600 rounded-full filter blur-2xl opacity-20 animate-pulse" />
        <div className="absolute -bottom-4 -left-4 w-24 h-24 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full filter blur-2xl opacity-20 animate-pulse animation-delay-2000" />
      </div>

      {/* Custom animations */}
      <style jsx>{`
        @keyframes blob {
          0%, 100% {
            transform: translate(0px, 0px) scale(1);
          }
          33% {
            transform: translate(30px, -50px) scale(1.1);
          }
          66% {
            transform: translate(-20px, 20px) scale(0.9);
          }
        }
        .animate-blob {
          animation: blob 7s infinite;
        }
        .animation-delay-2000 {
          animation-delay: 2s;
        }
        .animation-delay-4000 {
          animation-delay: 4s;
        }
      `}</style>
    </div>
  )
}
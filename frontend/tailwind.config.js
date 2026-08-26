/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['Geist', 'Inter', 'sans-serif'],
      },
      colors: {
        primary: {
          DEFAULT: '#7C5CFF',
          hover: '#6b47ff',
        },
        surface: {
          DEFAULT: '#161922',
          hover: '#1e2330',
        },
        bg: {
          deep: '#0F1117',
        },
        accent: {
          green: '#10B981',
          red: '#EF4444',
          blue: '#3B82F6',
          yellow: '#F59E0B',
          teal: '#14B8A6',
          indigo: '#6366F1',
        },
      },
      backdropBlur: {
        xs: '2px',
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      boxShadow: {
        glass: '0 8px 32px 0 rgba(0, 0, 0, 0.37)',
        primary: '0 8px 24px -6px rgba(124, 92, 255, 0.4)',
        green: '0 8px 24px -6px rgba(16, 185, 129, 0.3)',
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
};

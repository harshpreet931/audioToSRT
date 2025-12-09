/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./*.html", "./*.js"],
  theme: {
    extend: {
      colors: {
        // Base surfaces
        base: '#0c0c0e',
        elevated: '#151517',
        inset: '#0a0a0b',
        
        // Accent system - burnt orange
        accent: {
          DEFAULT: '#e07a3a',
          hover: '#e8894f',
          glow: 'rgba(224, 122, 58, 0.25)',
          dim: 'rgba(224, 122, 58, 0.12)',
        },
        
        // Text hierarchy
        txt: {
          primary: '#e8e8e8',
          secondary: '#787882',
          dimmed: '#47474f',
        },
        
        // Semantic colors
        success: '#3dd68c',
        warning: '#f0b429',
        error: '#e5484d',
        
        // Border system
        line: {
          dim: 'rgba(255, 255, 255, 0.06)',
          bright: 'rgba(255, 255, 255, 0.12)',
          accent: 'rgba(224, 122, 58, 0.4)',
        }
      },
      fontFamily: {
        sans: ['Geist', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"Berkeley Mono"', '"JetBrains Mono"', 'Consolas', 'monospace'],
      },
      fontSize: {
        '2xs': ['0.65rem', { lineHeight: '1' }],
      },
      borderRadius: {
        DEFAULT: '4px',
        sm: '3px',
        md: '6px',
        lg: '10px',
        xl: '16px',
      },
      boxShadow: {
        'glow': '0 0 20px rgba(224, 122, 58, 0.3)',
        'glow-sm': '0 0 10px rgba(224, 122, 58, 0.2)',
        'inset-dark': 'inset 0 2px 4px rgba(0, 0, 0, 0.4)',
      },
      animation: {
        'pulse-slow': 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.3s ease-out',
        'dash': 'dash 1.5s linear infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(4px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        dash: {
          '0%': { strokeDashoffset: '0' },
          '100%': { strokeDashoffset: '-20' },
        },
      },
    },
  },
  plugins: [],
}

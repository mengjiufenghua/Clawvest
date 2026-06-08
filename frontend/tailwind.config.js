/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#fff3ee',
          100: '#ffe6d4',
          200: '#ffc9a8',
          300: '#ffa36b',
          400: '#ff7b3d',
          500: '#ff6b35',
          600: '#ed5120',
          700: '#c63d17',
          800: '#9d3219',
          900: '#7f2d18',
        },
      },
    },
  },
  plugins: [],
}

/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["**/templates/**/*.html", "./**/templates/**/*.html"],
  theme: {
    extend: {
      colors: {
        primary: {
          25:  '#f0f4ff',
          50:  '#e0eaff',
          100: '#f0f4ff',
          200: '#306bdd',
          300: '#2f5aad',
          400: '#2a519c',
          500: '#254382',
          600: '#1e3566',
          700: '#1a2d54',
          800: '#162442',
          900: '#121f35',
        },
      },
    },
  },
  plugins: [],
  darkMode: 'class'
};

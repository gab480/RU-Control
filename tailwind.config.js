/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["**/templates/**/*.html","./**/templates/**/*.html",],
  theme: {
    extend: {
      colors: {
        primary: {
          100: "#f0f8ff", 200: "#306bdd", 300: "#2f5aad", 400: '#2a519c', 500: '#9fc1ffff'
        },
      },
    },
  },
  plugins: [],
  darkMode: 'class' 
};

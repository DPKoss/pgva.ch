/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Orbitron', 'Rajdhani', 'sans-serif'],
        mono: ['Share Tech Mono', 'monospace'],
      },
      colors: {
        synth: {
          bg: '#090414',       /* Fond nuit profonde Outrun */
          panel: '#140a29',    /* Panneaux violets sombres */
          cyan: '#00f0ff',     /* Néon cyan principal */
          magenta: '#ff2a85',  /* Néon magenta / rose électrique */
          purple: '#9d4edd',   /* Néon violet intermédiaire */
          green: '#00ffa3',    /* État DISPO (> seuil haut) */
          amber: '#ffb800',    /* État TENDU (entre seuil bas et seuil haut) */
          red: '#ff2a6d',      /* État PLEIN (< seuil bas) */
        },
      },
    },
  },
  plugins: [],
};

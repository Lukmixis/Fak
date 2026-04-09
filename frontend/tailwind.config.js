/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                primary: {
                    DEFAULT: '#1a5f7a', // Legacy Teal/Blue
                    dark: '#134b61',
                    light: '#2d7d9a',
                },
                secondary: {
                    DEFAULT: '#57c5b6',
                    dark: '#159895',
                },
                sidebar: {
                    DEFAULT: '#0f172a', // Dark Blue Background
                    hover: '#1e293b',
                    active: '#1a5f7a',
                },
                card: {
                    DEFAULT: '#1e293b', // Dark Card Background
                    hover: '#334155',
                },
                background: {
                    DEFAULT: '#0f172a', // Global Dark Background
                    paper: '#1e293b',
                },
                text: {
                    primary: '#f8fafc', // White text
                    secondary: '#94a3b8', // Gray text
                    muted: '#64748b',
                }
            },
        },
    },
    plugins: [],
}

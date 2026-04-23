import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'

const styles: Record<string, React.CSSProperties> = {
  root: { minHeight: '100vh', display: 'flex', flexDirection: 'column' },
  nav: {
    background: '#232f3e',
    color: '#fff',
    padding: '0 24px',
    display: 'flex',
    alignItems: 'center',
    gap: '32px',
    height: '56px',
  },
  brand: {
    fontWeight: 700,
    fontSize: '16px',
    color: '#ff9900',
    textDecoration: 'none',
    letterSpacing: '0.5px',
  },
  navLink: {
    color: '#d5dbdb',
    textDecoration: 'none',
    fontSize: '14px',
    padding: '4px 0',
    borderBottom: '2px solid transparent',
    transition: 'color 0.15s, border-color 0.15s',
  },
  navLinkActive: {
    color: '#fff',
    borderBottomColor: '#ff9900',
  },
  main: {
    flex: 1,
    maxWidth: '960px',
    width: '100%',
    margin: '0 auto',
    padding: '32px 24px',
  },
  footer: {
    textAlign: 'center',
    padding: '16px',
    fontSize: '12px',
    color: '#6c757d',
    borderTop: '1px solid #dee2e6',
  },
}

function NavLink({ to, children }: { to: string; children: ReactNode }) {
  const { pathname } = useLocation()
  const isActive = pathname.startsWith(to) && to !== '/'
  return (
    <Link to={to} style={{ ...styles.navLink, ...(isActive ? styles.navLinkActive : {}) }}>
      {children}
    </Link>
  )
}

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <div style={styles.root}>
      <nav style={styles.nav}>
        <Link to="/jobs/new" style={styles.brand}>
          ✍ Blog Writing Machine
        </Link>
        <NavLink to="/jobs/new">New Job</NavLink>
      </nav>
      <main style={styles.main}>{children}</main>
      <footer style={styles.footer}>
        AWS Blog Writing Machine · Powered by Amazon Bedrock &amp; Step Functions
      </footer>
    </div>
  )
}

import { Link, Route, Routes } from 'react-router-dom'
import { LogoMark } from './components/Icons'
import TabNav from './components/TabNav'
import InfoPage from './pages/InfoPage'
import JobPage from './pages/JobPage'
import ProcessPage from './pages/ProcessPage'
import SettingsPage from './pages/SettingsPage'

function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="wrap topbar-inner">
          <Link to="/" className="brand" aria-label="Sortify – home">
            <LogoMark className="brand-mark" />
            <span className="wordmark">Sortify</span>
          </Link>
          <TabNav
            label="Main navigation"
            tabs={[
              { to: '/', label: 'Process', match: ['/jobs/'] },
              { to: '/settings', label: 'Settings' },
              { to: '/info', label: 'Info' },
            ]}
          />
        </div>
      </header>

      <main className="wrap page">
        <Routes>
          <Route path="/" element={<ProcessPage />} />
          <Route path="/jobs/:id" element={<JobPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/info" element={<InfoPage />} />
        </Routes>
      </main>

      <footer className="wrap footer">
        <span className="mono">Sortify v0.1 · beta</span>
      </footer>
    </div>
  )
}

export default App

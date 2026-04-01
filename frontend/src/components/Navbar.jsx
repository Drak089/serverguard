import { useNavigate } from 'react-router-dom'

export default function Navbar() {
  const navigate = useNavigate()

  function logout() {
    localStorage.removeItem('sg_token')
    navigate('/login')
  }

  return (
    <nav className="border-b border-gray-800 bg-gray-900 px-6 py-3 flex items-center justify-between">
      <button onClick={() => navigate('/')} className="flex items-center gap-2 text-brand-500 hover:text-brand-400">
        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955
               11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824
               10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
        <span className="font-semibold text-white">ServerGuard</span>
      </button>
      <button onClick={logout} className="text-sm text-gray-400 hover:text-white transition-colors">
        Sign out
      </button>
    </nav>
  )
}

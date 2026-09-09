import { useEffect, useState } from "react"

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...")

  useEffect(() => {
    fetch("http://127.0.0.1:8000/health")
      .then((response) => response.json())
      .then((data) => {
        setBackendStatus(data.status)
      })
      .catch(() => {
        setBackendStatus("Backend unavailable")
      })
  }, [])

  return (
    <div className="min-h-screen bg-gray-100 flex items-center justify-center">
      <div className="bg-white p-10 rounded-2xl shadow-lg text-center">
        <h1 className="text-4xl font-bold text-gray-900">
          IntelliDocs
        </h1>

        <p className="mt-4 text-gray-600">
          Intelligent Document Q&A Platform
        </p>

        <div className="mt-6">
          <p className="text-sm text-gray-500">
            Backend Status
          </p>

          <p className="mt-2 text-xl font-semibold">
            {backendStatus}
          </p>
        </div>
      </div>
    </div>
  )
}

export default App
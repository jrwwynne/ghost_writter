import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import CreateJob from './pages/CreateJob'
import JobDetail from './pages/JobDetail'
import Review from './pages/Review'
import Outputs from './pages/Outputs'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Navigate to="/jobs/new" replace />} />
        <Route path="/jobs/new" element={<CreateJob />} />
        <Route path="/jobs/:jobId" element={<JobDetail />} />
        <Route path="/jobs/:jobId/review" element={<Review />} />
        <Route path="/jobs/:jobId/outputs" element={<Outputs />} />
      </Routes>
    </Layout>
  )
}

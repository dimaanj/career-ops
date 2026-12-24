import { useCallback, useState } from 'react'
import { api } from './api'
import { useApi } from './hooks/useApi'
import { useEventStream } from './hooks/useEventStream'
import { AgentStatus } from './components/AgentStatus'
import { ApprovalDetail } from './components/ApprovalDetail'
import { ApprovalList } from './components/ApprovalList'
import { BottomNav, type TabKey } from './components/BottomNav'
import { Dashboard } from './components/Dashboard'
import { VacancyDetail } from './components/VacancyDetail'
import { VacancyList } from './components/VacancyList'

export default function App() {
  const [tab, setTab] = useState<TabKey>('dashboard')
  const [refreshKey, setRefreshKey] = useState(0)
  const [vacancyId, setVacancyId] = useState<number | null>(null)
  const [approvalId, setApprovalId] = useState<number | null>(null)

  const bump = useCallback(() => setRefreshKey((value) => value + 1), [])
  useEventStream(bump)
  const summaryState = useApi(() => api.summary(), [refreshKey])
  const pendingCount = summaryState.data?.approvals_pending ?? 0

  const openVacancy = (id: number) => {
    setApprovalId(null)
    setVacancyId(id)
  }

  const openApproval = (id: number) => {
    setVacancyId(null)
    setApprovalId(id)
  }

  const closeDetail = () => {
    setVacancyId(null)
    setApprovalId(null)
    bump()
  }

  const detailOpen = vacancyId !== null || approvalId !== null

  return (
    <div className="app">
      <main className="app__content">
        {vacancyId !== null ? (
          <VacancyDetail
            id={vacancyId}
            refreshKey={refreshKey}
            onBack={closeDetail}
            onOpenApproval={openApproval}
          />
        ) : approvalId !== null ? (
          <ApprovalDetail
            id={approvalId}
            refreshKey={refreshKey}
            onBack={closeDetail}
            onChanged={bump}
          />
        ) : tab === 'dashboard' ? (
          <Dashboard refreshKey={refreshKey} onNavigate={setTab} />
        ) : tab === 'vacancies' ? (
          <VacancyList refreshKey={refreshKey} onSelect={openVacancy} />
        ) : tab === 'approvals' ? (
          <ApprovalList refreshKey={refreshKey} onSelect={openApproval} />
        ) : (
          <AgentStatus refreshKey={refreshKey} />
        )}
      </main>
      {!detailOpen && <BottomNav active={tab} onChange={setTab} approvalsCount={pendingCount} />}
    </div>
  )
}

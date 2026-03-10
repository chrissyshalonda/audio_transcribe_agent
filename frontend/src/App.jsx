import React, { useState, useEffect } from 'react';
import Uploader from './components/Uploader';
import TranscriptViewer from './components/TranscriptViewer';
import ChatBox from './components/ChatBox';

function App() {
    const [jobId, setJobId] = useState(null);
    const [jobStatus, setJobStatus] = useState(null);
    const [transcriptData, setTranscriptData] = useState(null);
    const [jobs, setJobs] = useState([]);
    const [isLoadingJobs, setIsLoadingJobs] = useState(false);

    const fetchJobs = async () => {
        try {
            setIsLoadingJobs(true);
            const res = await fetch('http://localhost:8000/api/v1/jobs?status=completed');
            if (res.ok) {
                const data = await res.json();
                setJobs(data);
            }
        } catch (e) {
            console.error("Failed to load jobs list", e);
        } finally {
            setIsLoadingJobs(false);
        }
    };

    useEffect(() => {
        // Load existing completed jobs on initial load
        fetchJobs();
    }, []);

    const handleUploadSuccess = (id) => {
        setJobId(id);
        setJobStatus('pending');
        pollStatus(id);
        // Refresh list so the new job appears once completed
        fetchJobs();
    };

    const pollStatus = async (id) => {
        const interval = setInterval(async () => {
            try {
                const res = await fetch(`http://localhost:8000/api/v1/jobs/${id}`);
                if (res.ok) {
                    const data = await res.json();
                    setJobStatus(data.status);
                    if (data.status === 'completed' || data.status === 'failed') {
                        clearInterval(interval);
                        if (data.status === 'completed') {
                            setTranscriptData(data);
                            // Ensure jobs list is fresh once processing finishes
                            fetchJobs();
                        }
                    }
                }
            } catch (e) {
                console.error("Polling error", e);
            }
        }, 5000);
    };

    const handleSelectExistingJob = async (id) => {
        try {
            setJobId(id);
            setJobStatus('pending');
            setTranscriptData(null);

            const res = await fetch(`http://localhost:8000/api/v1/jobs/${id}`);
            if (res.ok) {
                const data = await res.json();
                setTranscriptData(data);
                setJobStatus(data.status);
            }
        } catch (e) {
            console.error("Failed to load existing job", e);
        }
    };

    return (
        <>
            <header className="app-header">
                <h1>Vocalize.ai</h1>
                <div style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                    By Antigravity
                </div>
            </header>

            <main className="main-container">
                <div className="left-sidebar">
                    <Uploader onUploadSuccess={handleUploadSuccess} status={jobStatus} />
                    <div className="glass-panel" style={{ marginTop: '1rem', padding: '0.75rem' }}>
                        <div style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.5rem' }}>
                            Existing transcripts
                        </div>
                        {isLoadingJobs && (
                            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Loading...</div>
                        )}
                        {!isLoadingJobs && jobs.length === 0 && (
                            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                                No completed transcripts yet.
                            </div>
                        )}
                        {!isLoadingJobs && jobs.length > 0 && (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', maxHeight: 220, overflowY: 'auto' }}>
                                {jobs.map(j => (
                                    <button
                                        key={j.id}
                                        onClick={() => handleSelectExistingJob(j.id)}
                                        className="upload-btn"
                                        style={{
                                            width: '100%',
                                            margin: 0,
                                            padding: '0.35rem 0.5rem',
                                            fontSize: '0.8rem',
                                            textAlign: 'left',
                                            background: j.id === jobId ? 'rgba(99, 102, 241, 0.25)' : undefined
                                        }}
                                    >
                                        <div style={{ fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                            {j.filename}
                                        </div>
                                        <div style={{ fontSize: '0.7rem', opacity: 0.8 }}>
                                            {j.status}
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>
                    <ChatBox jobId={jobId} />
                </div>

                <div className="main-content">
                    <TranscriptViewer data={transcriptData} status={jobStatus} jobId={jobId} />
                </div>
            </main>
        </>
    );
}

export default App;

import React, { useState } from 'react';

export default function TranscriptViewer({ data, status, jobId }) {
    const [searchQuery, setSearchQuery] = useState('');
    const [searchResults, setSearchResults] = useState([]);
    const [isSearching, setIsSearching] = useState(false);

    const handleSearch = async (e) => {
        e.preventDefault();
        if (!searchQuery.trim() || !jobId) return;

        setIsSearching(true);
        try {
            const res = await fetch('http://localhost:8000/api/v1/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: searchQuery, job_id: jobId })
            });
            const result = await res.json();
            setSearchResults(result.results.map(r => r.text));
        } catch (err) {
            console.error("Search failed", err);
        } finally {
            setIsSearching(false);
        }
    };

    const highlightText = (text) => {
        if (!searchResults.length) return text;
        // Simple highlight approach: if text partially matches any full-text search result chunk, highlight roughly.
        // In a real app, we'd do exact span matching or use regex.
        for (const res of searchResults) {
            if (text.includes(res)) {
                return <span className="highlight">{text}</span>;
            }
        }
        return text;
    };

    if (status === 'pending' || status === 'processing') {
        return (
            <div className="glass-panel transcript-panel" style={{ alignItems: 'center', justifyContent: 'center' }}>
                <div className="spinner" style={{ width: 40, height: 40, borderWidth: 4, marginBottom: '1rem' }}></div>
                <h2 style={{ color: 'var(--text-secondary)' }}>Processing Magic...</h2>
                <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>Transcribing, Diarizing, and Embedding your media.</p>
            </div>
        );
    }

    if (!data) {
        return (
            <div className="glass-panel transcript-panel" style={{ alignItems: 'center', justifyContent: 'center' }}>
                <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="var(--panel-border)" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                    <line x1="16" y1="13" x2="8" y2="13"></line>
                    <line x1="16" y1="17" x2="8" y2="17"></line>
                    <polyline points="10 9 9 9 8 9"></polyline>
                </svg>
                <h2 style={{ color: 'var(--text-secondary)', marginTop: '1rem' }}>No Transcript Yet</h2>
                <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>Upload a file to get started.</p>
            </div>
        );
    }

    return (
        <div className="glass-panel transcript-panel">
            <div className="transcript-header">
                <h2>Transcript</h2>
                <form onSubmit={handleSearch} style={{ display: 'flex', gap: '0.5rem' }}>
                    <input
                        type="text"
                        className="search-box"
                        placeholder="Semantic search across transcript..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                    />
                    <button type="submit" className="upload-btn" style={{ width: 'auto', margin: 0, padding: '0.5rem 1rem' }} disabled={isSearching}>
                        {isSearching ? '...' : 'Search'}
                    </button>
                </form>
            </div>
            <div className="transcript-content">
                {searchResults.length > 0 && (
                    <div style={{ marginBottom: '2rem', padding: '1rem', background: 'rgba(99, 102, 241, 0.1)', borderRadius: '8px', border: '1px solid var(--accent-color)' }}>
                        <h4 style={{ color: 'var(--accent-color)', marginBottom: '0.5rem' }}>Semantic Search Results:</h4>
                        {searchResults.map((res, i) => (
                            <p key={i} style={{ fontSize: '0.9rem', marginBottom: '0.5rem' }}>"{res}"</p>
                        ))}
                        <button onClick={() => setSearchResults([])} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.8rem', marginTop: '0.5rem' }}>Clear Results</button>
                    </div>
                )}

                {data.segments && data.segments.length > 0 ? (
                    data.segments.map((seg, i) => (
                        <div key={i} className="segment">
                            <span className="speaker-tag" data-speaker={seg.speaker || "SPEAKER_00"}>
                                {seg.speaker || "Speaker"} [{Math.floor(seg.start)}s]
                            </span>
                            <p className="segment-text">{highlightText(seg.text)}</p>
                        </div>
                    ))
                ) : (
                    <div className="segment">
                        <span className="speaker-tag" data-speaker="SPEAKER_00">Full Text</span>
                        <p className="segment-text">{highlightText(data.full_text)}</p>
                    </div>
                )}
            </div>
        </div>
    );
}

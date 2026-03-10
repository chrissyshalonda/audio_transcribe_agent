import React, { useState } from 'react';

export default function Uploader({ onUploadSuccess, status }) {
    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);

    const handleFileChange = (e) => {
        if (e.target.files && e.target.files.length > 0) {
            setFile(e.target.files[0]);
        }
    };

    const handleUpload = async () => {
        if (!file) return;
        setUploading(true);
        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch("http://localhost:8000/api/v1/upload", {
                method: "POST",
                body: formData,
            });
            const data = await res.json();
            onUploadSuccess(data.job_id);
        } catch (err) {
            console.error(err);
            alert("Upload failed.");
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="glass-panel uploader">
            <div className="upload-icon">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                    <polyline points="17 8 12 3 7 8"></polyline>
                    <line x1="12" y1="3" x2="12" y2="15"></line>
                </svg>
            </div>
            <h3 style={{ marginBottom: "0.5rem" }}>Upload Audio/Video</h3>
            <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem", marginBottom: "1rem" }}>Supported formats: MP3, WAV, MP4 (Max 24h)</p>

            <input type="file" id="audio-upload" onChange={handleFileChange} style={{ display: 'none' }} accept="audio/*,video/*" />
            <label htmlFor="audio-upload" style={{ cursor: 'pointer', display: 'block', padding: '1rem', border: '1px dashed var(--panel-border)', borderRadius: '8px', marginBottom: '1rem' }}>
                {file ? file.name : "Select a file..."}
            </label>

            <button
                className="upload-btn"
                onClick={handleUpload}
                disabled={!file || uploading || (status === 'processing' || status === 'pending')}
            >
                {uploading ? "Uploading..." : "Process Media"}
            </button>

            {status && (
                <div className="status-indicator">
                    {status === 'pending' || status === 'processing' ? <div className="spinner"></div> : null}
                    <span>Status: <strong style={{ color: status === 'completed' ? 'var(--success-color)' : (status === 'failed' ? 'var(--error-color)' : 'var(--accent-color)') }}>{status.toUpperCase()}</strong></span>
                </div>
            )}
        </div>
    );
}

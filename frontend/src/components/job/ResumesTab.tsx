import { useState, useEffect } from 'react';
import { api } from '../../services';
import type { Resume } from '../../types';
import { CreateResumeModal } from './CreateResumeModal';

export function ResumesTab() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [masterResumeId, setMasterResumeId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);

  useEffect(() => {
    loadResumes();
  }, []);

  const loadResumes = async () => {
    setLoading(true);
    try {
      const data = await api.listResumes();
      setResumes(data as Resume[]);

      const master = (await api.getMasterResume()) as Resume | null;
      if (master) {
        setMasterResumeId(master.id);
      }
    } catch (error) {
      console.error('Failed to load resumes:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSetMaster = async (resumeId: string) => {
    try {
      await api.updateResume(resumeId, { is_master: true });
      setMasterResumeId(resumeId);
    } catch (error) {
      console.error('Failed to set master resume:', error);
    }
  };

  const handleDelete = async (resumeId: string, resumeName: string) => {
    if (confirm(`Delete "${resumeName}"?`)) {
      try {
        await api.deleteResume(resumeId);
        setResumes(resumes.filter((r) => r.id !== resumeId));
        if (masterResumeId === resumeId) {
          setMasterResumeId(null);
        }
      } catch (error) {
        console.error('Failed to delete resume:', error);
      }
    }
  };

  const handleResumeCreated = (resume: Resume) => {
    setResumes([resume, ...resumes]);
  };

  if (loading) {
    return (
      <div className="p-8 text-center">
        <div className="animate-spin h-8 w-8 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-gray-500">Loading resumes...</p>
      </div>
    );
  }

  return (
    <div className="p-4">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-900">Resumes</h2>
        <button
          onClick={() => setShowCreateModal(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700"
        >
          + Create Resume
        </button>
      </div>

      <div className="mb-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
        <h3 className="font-medium text-blue-900 mb-2">Master Resume</h3>
        <p className="text-sm text-blue-700">
          The <strong>Master Resume</strong> is your source resume. All resume variants are generated from it.
          Set one resume as "Master" to use it for job applications.
        </p>
      </div>

      {resumes.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <div className="mb-4">
            <svg className="w-16 h-16 mx-auto text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <p className="text-lg font-medium text-gray-700 mb-2">No resumes yet</p>
          <p className="text-sm mb-4">Create your first resume to get started</p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700"
          >
            Create Resume
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {resumes.map((resume) => (
            <div
              key={resume.id}
              className={`p-4 rounded-lg border ${
                masterResumeId === resume.id
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 bg-white'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold text-gray-900">{resume.name}</h3>
                    {masterResumeId === resume.id && (
                      <span className="px-2 py-0.5 bg-blue-600 text-white text-xs rounded-full">
                        Master
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-600 mt-1">
                    {resume.contact?.email || 'No email'}
                  </p>
                  <p className="text-xs text-gray-400 mt-1">
                    Created: {new Date(resume.createdAt || Date.now()).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {masterResumeId !== resume.id && (
                    <button
                      onClick={() => handleSetMaster(resume.id)}
                      className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                    >
                      Set as Master
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(resume.id, resume.name)}
                    className="text-sm text-red-600 hover:text-red-700 font-medium"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showCreateModal && (
        <CreateResumeModal
          onClose={() => setShowCreateModal(false)}
          onCreated={handleResumeCreated}
        />
      )}
    </div>
  );
}

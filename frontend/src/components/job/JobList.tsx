import { useState, useEffect } from 'react';
import { api } from '../../services';
import type { JobDescription } from '../../types';

interface JobListProps {
  onSelectJob: (job: JobDescription) => void;
  onEditJob: (job: JobDescription) => void;
}

export function JobList({ onSelectJob, onEditJob }: JobListProps) {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [filteredJobs, setFilteredJobs] = useState<JobDescription[]>([]);

  useEffect(() => {
    loadJobs();
  }, []);

  useEffect(() => {
    if (!searchQuery.trim()) {
      setFilteredJobs(jobs);
    } else {
      const query = searchQuery.toLowerCase();
      setFilteredJobs(
        jobs.filter(
          (job) =>
            job.title.toLowerCase().includes(query) ||
            job.company.toLowerCase().includes(query) ||
            job.description.toLowerCase().includes(query)
        )
      );
    }
  }, [searchQuery, jobs]);

  const loadJobs = async () => {
    try {
      const data = await api.listJobs();
      setJobs(data as JobDescription[]);
      setFilteredJobs(data as JobDescription[]);
    } catch (error) {
      console.error('Failed to load jobs:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (jobId: string, jobTitle: string) => {
    if (confirm(`Delete "${jobTitle}"?`)) {
      try {
        await api.deleteJob(jobId);
        setJobs(jobs.filter((j) => j.id !== jobId));
      } catch (error) {
        console.error('Failed to delete job:', error);
        alert('Failed to delete job');
      }
    }
  };

  if (loading) {
    return (
      <div className="p-8 text-center">
        <div className="animate-spin h-8 w-8 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-gray-500">Loading jobs...</p>
      </div>
    );
  }

  return (
    <div className="p-4">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-900">Saved Jobs</h2>
        <span className="text-sm text-gray-500">{filteredJobs.length} jobs</span>
      </div>

      <div className="mb-4">
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search jobs..."
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {filteredJobs.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          {searchQuery ? 'No jobs match your search' : 'No saved jobs yet'}
        </div>
      ) : (
        <div className="space-y-3">
          {filteredJobs.map((job) => (
            <JobCard
              key={job.id}
              job={job}
              onClick={() => onSelectJob(job)}
              onEdit={() => onEditJob(job)}
              onDelete={() => handleDelete(job.id, job.title)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

interface JobCardProps {
  job: JobDescription;
  onClick: () => void;
  onEdit: () => void;
  onDelete: () => void;
}

function JobCard({ job, onClick, onEdit, onDelete }: JobCardProps) {
  const skills = job.skills_required || job.skillsRequired || [];
  const confidence = 0.85;

  return (
    <div
      className="bg-white rounded-lg border border-gray-200 p-4 hover:shadow-md transition-shadow cursor-pointer"
      onClick={onClick}
    >
      <div className="flex justify-between items-start">
        <div className="flex-1">
          <h3 className="font-semibold text-gray-900">{job.title}</h3>
          <p className="text-sm text-gray-600">{job.company}</p>
          <div className="flex flex-wrap items-center gap-2 mt-2 text-xs text-gray-500">
            {job.location && <span>{job.location}</span>}
            {job.remote && (
              <>
                <span>•</span>
                <span className="capitalize text-green-600">{job.remote}</span>
              </>
            )}
            {job.salary_range && (
              <>
                <span>•</span>
                <span className="text-green-600 font-medium">{job.salary_range}</span>
              </>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 ml-4">
          <span
            className={`px-2 py-0.5 rounded text-xs font-medium ${
              confidence >= 0.7
                ? 'bg-green-100 text-green-700'
                : confidence >= 0.4
                ? 'bg-yellow-100 text-yellow-700'
                : 'bg-red-100 text-red-700'
            }`}
          >
            {Math.round(confidence * 100)}%
          </span>
        </div>
      </div>

      {skills.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1">
          {skills.slice(0, 5).map((skill, i) => (
            <span
              key={i}
              className="px-2 py-0.5 bg-gray-100 text-gray-600 text-xs rounded"
            >
              {skill}
            </span>
          ))}
          {skills.length > 5 && (
            <span className="text-xs text-gray-400">+{skills.length - 5} more</span>
          )}
        </div>
      )}

      <div className="mt-3 flex items-center gap-3">
        <button
          onClick={(e) => {
            e.stopPropagation();
            onEdit();
          }}
          className="text-sm text-blue-600 hover:text-blue-700 font-medium"
        >
          Edit
        </button>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          className="text-sm text-red-600 hover:text-red-700 font-medium"
        >
          Delete
        </button>
        <span className="text-xs text-gray-400 ml-auto">
          {new Date(job.scraped_at || Date.now()).toLocaleDateString()}
        </span>
      </div>
    </div>
  );
}

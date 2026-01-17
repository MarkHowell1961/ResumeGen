import type { JobDescription } from '../../types';

interface JobPreviewProps {
  job: JobDescription;
  compact?: boolean;
}

export function JobPreview({ job, compact = false }: JobPreviewProps) {
  const skills = job.skills_required || job.skillsRequired || [];
  const requirements = job.requirements || [];
  const niceToHave = job.nice_to_have || job.niceToHave || [];
  const responsibilities = job.responsibilities || [];
  const keywords = job.keywords || [];
  const jobType = job.job_type || job.jobType;
  const salaryRange = job.salary_range || job.salaryRange;

  if (compact) {
    return (
      <div className="p-4 bg-white rounded-lg border border-gray-200">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="font-semibold text-gray-900">{job.title}</h3>
            <p className="text-sm text-gray-600">{job.company}</p>
          </div>
          <div className="text-right text-xs text-gray-500">
            {job.location && <p>{job.location}</p>}
            {job.remote && <p className="text-primary-600">{job.remote}</p>}
          </div>
        </div>
        {skills.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {skills.slice(0, 5).map((skill, i) => (
              <span
                key={i}
                className="px-2 py-0.5 bg-primary-100 text-primary-700 text-xs rounded"
              >
                {skill}
              </span>
            ))}
            {skills.length > 5 && (
              <span className="text-xs text-gray-500">+{skills.length - 5} more</span>
            )}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-gray-100 bg-gray-50">
        <div className="flex justify-between items-start">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{job.title}</h2>
            <p className="text-gray-600">{job.company}</p>
          </div>
          <div className="text-right text-sm">
            {job.location && (
              <p className="text-gray-600">{job.location}</p>
            )}
            <div className="flex gap-2 mt-1">
              {jobType && (
                <span className="px-2 py-0.5 bg-gray-200 text-gray-700 text-xs rounded">
                  {jobType}
                </span>
              )}
              {job.remote && (
                <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded">
                  {job.remote}
                </span>
              )}
            </div>
          </div>
        </div>
        {salaryRange && (
          <p className="mt-2 text-sm text-green-600 font-medium">{salaryRange}</p>
        )}
      </div>

      {/* Skills */}
      {skills.length > 0 && (
        <div className="p-4 border-b border-gray-100">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Required Skills</h3>
          <div className="flex flex-wrap gap-1">
            {skills.map((skill, i) => (
              <span
                key={i}
                className="px-2 py-1 bg-primary-100 text-primary-700 text-xs rounded"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Requirements */}
      {requirements.length > 0 && (
        <div className="p-4 border-b border-gray-100">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Requirements</h3>
          <ul className="space-y-1">
            {requirements.map((req, i) => (
              <li key={i} className="text-sm text-gray-600 flex">
                <span className="mr-2 text-gray-400">•</span>
                <span>{req}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Nice to Have */}
      {niceToHave.length > 0 && (
        <div className="p-4 border-b border-gray-100">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Nice to Have</h3>
          <ul className="space-y-1">
            {niceToHave.map((item, i) => (
              <li key={i} className="text-sm text-gray-600 flex">
                <span className="mr-2 text-gray-400">•</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Responsibilities */}
      {responsibilities.length > 0 && (
        <div className="p-4 border-b border-gray-100">
          <h3 className="text-sm font-medium text-gray-900 mb-2">Responsibilities</h3>
          <ul className="space-y-1">
            {responsibilities.map((resp, i) => (
              <li key={i} className="text-sm text-gray-600 flex">
                <span className="mr-2 text-gray-400">•</span>
                <span>{resp}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Benefits */}
      {job.benefits && (
        <div className="p-4 border-b border-gray-100 bg-green-50">
          <h3 className="text-sm font-medium text-green-800 mb-2">Benefits</h3>
          <div className="space-y-1 text-sm">
            {job.benefits.health_insurance && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">🏥</span>
                <span className="text-gray-700">
                  Health: {job.benefits.health_insurance.type}
                  {job.benefits.health_insurance.coverage && ` (${job.benefits.health_insurance.coverage})`}
                </span>
              </div>
            )}
            {job.benefits.retirement && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">💰</span>
                <span className="text-gray-700">
                  Retirement: {job.benefits.retirement.type}
                </span>
              </div>
            )}
            {job.benefits.time_off && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">🏖️</span>
                <span className="text-gray-700">
                  Time Off: {job.benefits.time_off.type}
                </span>
              </div>
            )}
            {job.benefits.other && job.benefits.other.length > 0 && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">✨</span>
                <span className="text-gray-700">
                  Other: {job.benefits.other.join(', ')}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Description */}
      <div className="p-4">
        <h3 className="text-sm font-medium text-gray-900 mb-2">Description</h3>
        <p className="text-sm text-gray-600 whitespace-pre-wrap line-clamp-6">
          {job.description}
        </p>
      </div>

      {/* Keywords */}
      {keywords.length > 0 && (
        <div className="p-4 border-t border-gray-100 bg-gray-50">
          <h3 className="text-xs font-medium text-gray-500 mb-2">Keywords</h3>
          <div className="flex flex-wrap gap-1">
            {keywords.map((keyword, i) => (
              <span
                key={i}
                className="px-2 py-0.5 bg-gray-200 text-gray-600 text-xs rounded"
              >
                {keyword}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

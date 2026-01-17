interface JobBenefits {
  health_insurance?: {
    type: string;
    coverage?: string;
    details?: string;
  };
  retirement?: {
    type: string;
    details?: string;
  };
  time_off?: {
    type: string;
    details?: string;
  };
  other?: string[];
}

interface JobDescription {
  id: string;
  url: string;
  title: string;
  company: string;
  location?: string | null;
  salary_range?: string | null;
  job_type?: string | null;
  jobType?: string | null;
  remote?: string | null;
  description: string;
  requirements: string[];
  nice_to_have?: string[];
  niceToHave?: string[];
  responsibilities: string[];
  keywords: string[];
  skills_required?: string[];
  skillsRequired?: string[];
  benefits?: JobBenefits;
}

interface LLMJobResultProps {
  job: JobDescription;
  confidence: number;
  notes?: string;
  onAccept: () => void;
  onEdit: () => void;
}

export function LLMJobResult({
  job,
  confidence,
  notes,
  onAccept,
  onEdit,
}: LLMJobResultProps) {
  const getConfidenceColor = (score: number) => {
    if (score >= 0.9) return 'bg-green-100 text-green-800 border-green-200';
    if (score >= 0.7) return 'bg-yellow-100 text-yellow-800 border-yellow-200';
    return 'bg-red-100 text-red-800 border-red-200';
  };

  const requirements = job.requirements || [];
  const niceToHave = job.nice_to_have || job.niceToHave || [];
  const responsibilities = job.responsibilities || [];
  const skills = job.skills_required || job.skillsRequired || [];

  return (
    <div className="border rounded-xl p-6 bg-white shadow-sm">
      <div className="flex items-center justify-between mb-6 pb-4 border-b">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">AI Analysis Complete</h3>
          <p className="text-sm text-gray-500">Extracted from {new URL(job.url).hostname}</p>
        </div>
        <span
          className={`px-3 py-1 rounded-full text-sm font-medium border ${getConfidenceColor(
            confidence
          )}`}
        >
          {Math.round(confidence * 100)}% confident
        </span>
      </div>

      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">{job.title}</h2>
        <div className="flex flex-wrap items-center gap-2 mt-2 text-gray-600">
          <span className="font-medium text-gray-900">{job.company}</span>
          {job.location && (
            <>
              <span className="text-gray-400">•</span>
              <span>{job.location}</span>
            </>
          )}
          {job.remote && (
            <>
              <span className="text-gray-400">•</span>
              <span className="capitalize">{job.remote}</span>
            </>
          )}
          {job.job_type && (
            <>
              <span className="text-gray-400">•</span>
              <span className="capitalize">{job.job_type.replace('-', ' ')}</span>
            </>
          )}
        </div>
      </div>

      {job.description && (
        <div className="mb-6">
          <h4 className="font-medium text-gray-700 mb-2">About the Role</h4>
          <p className="text-gray-600 leading-relaxed whitespace-pre-wrap">
            {job.description}
          </p>
        </div>
      )}

      {responsibilities.length > 0 && (
        <div className="mb-6">
          <h4 className="font-medium text-gray-700 mb-2">
            Responsibilities ({responsibilities.length})
          </h4>
          <ul className="space-y-2">
            {responsibilities.map((req, i) => (
              <li key={i} className="flex items-start">
                <span className="mr-2 text-blue-500 mt-1">•</span>
                <span className="text-gray-600">{req}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {requirements.length > 0 && (
        <div className="mb-6">
          <h4 className="font-medium text-gray-700 mb-2">Requirements ({requirements.length})</h4>
          <ul className="space-y-2">
            {requirements.map((req, i) => (
              <li key={i} className="flex items-start">
                <span className="mr-2 text-blue-600 mt-1">•</span>
                <span className="text-gray-600">{req}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {niceToHave.length > 0 && (
        <div className="mb-6">
          <h4 className="font-medium text-gray-700 mb-2">Nice to Have</h4>
          <ul className="space-y-1">
            {niceToHave.map((item, i) => (
              <li key={i} className="flex items-start text-sm">
                <span className="mr-2 text-gray-400 mt-1">+</span>
                <span className="text-gray-500">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {skills.length > 0 && (
        <div className="mb-6">
          <h4 className="font-medium text-gray-700 mb-2">Skills ({skills.length})</h4>
          <div className="flex flex-wrap gap-2">
            {skills.map((skill, i) => (
              <span
                key={i}
                className="px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-sm font-medium"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {job.benefits && (
        <div className="mb-6 p-4 bg-green-50 rounded-lg border border-green-200">
          <h4 className="font-medium text-green-800 mb-3">Benefits</h4>
          <div className="space-y-2 text-sm">
            {job.benefits.health_insurance && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">🏥</span>
                <div>
                  <span className="font-medium text-gray-700">Health:</span>{' '}
                  <span className="text-gray-600">{job.benefits.health_insurance.type}</span>
                  {job.benefits.health_insurance.coverage && (
                    <span className="text-gray-500"> ({job.benefits.health_insurance.coverage})</span>
                  )}
                  {job.benefits.health_insurance.details && (
                    <p className="text-gray-500 ml-5">{job.benefits.health_insurance.details}</p>
                  )}
                </div>
              </div>
            )}
            {job.benefits.retirement && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">💰</span>
                <div>
                  <span className="font-medium text-gray-700">Retirement:</span>{' '}
                  <span className="text-gray-600">{job.benefits.retirement.type}</span>
                  {job.benefits.retirement.details && (
                    <p className="text-gray-500 ml-5">{job.benefits.retirement.details}</p>
                  )}
                </div>
              </div>
            )}
            {job.benefits.time_off && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">🏖️</span>
                <div>
                  <span className="font-medium text-gray-700">Time Off:</span>{' '}
                  <span className="text-gray-600">{job.benefits.time_off.type}</span>
                  {job.benefits.time_off.details && (
                    <p className="text-gray-500 ml-5">{job.benefits.time_off.details}</p>
                  )}
                </div>
              </div>
            )}
            {job.benefits.other && job.benefits.other.length > 0 && (
              <div className="flex items-start">
                <span className="mr-2 text-green-600">✨</span>
                <div>
                  <span className="font-medium text-gray-700">Other:</span>{' '}
                  <span className="text-gray-600">{job.benefits.other.join(', ')}</span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {notes && (
        <div className="mb-6 p-3 bg-gray-50 rounded-lg border border-gray-200">
          <h4 className="font-medium text-gray-700 mb-1 text-sm">AI Notes</h4>
          <p className="text-gray-600 text-sm">{notes}</p>
        </div>
      )}

      <div className="flex gap-3 pt-4 border-t">
        <button
          onClick={onAccept}
          className="flex-1 px-4 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-medium transition-colors"
        >
          Use This Analysis
        </button>
        <button
          onClick={onEdit}
          className="px-4 py-2.5 border border-gray-300 rounded-lg hover:bg-gray-50 font-medium text-gray-700 transition-colors"
        >
          Edit Details
        </button>
      </div>
    </div>
  );
}

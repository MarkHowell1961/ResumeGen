import type { ResumeVariant } from '../../types';

interface VariantCardProps {
  variant: ResumeVariant;
  isSelected: boolean;
  onSelect: () => void;
  onPreview?: () => void;
}

const FOCUS_LABELS: Record<string, string> = {
  keyword_match: 'Keyword Optimized',
  experience_highlight: 'Experience Focused',
  skills_emphasis: 'Skills Emphasis',
  achievement_focus: 'Achievement Driven',
  balanced: 'Balanced',
};

const FOCUS_DESCRIPTIONS: Record<string, string> = {
  keyword_match: 'Maximizes keyword overlap with job requirements',
  experience_highlight: 'Emphasizes relevant work experience',
  skills_emphasis: 'Leads with matching skills',
  achievement_focus: 'Highlights quantified achievements',
  balanced: 'Balanced approach across all factors',
};

export function VariantCard({ variant, isSelected, onSelect, onPreview: _onPreview }: VariantCardProps) {
  const focusLabel = FOCUS_LABELS[variant.focus] || variant.focus;
  const matchScore = variant.matchScore ?? 0;

  const getMatchScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-50';
    if (score >= 60) return 'text-amber-600 bg-amber-50';
    return 'text-gray-600 bg-gray-50';
  };

  return (
    <div
      className={`
        relative p-4 border-2 rounded-xl transition-all cursor-pointer
        ${isSelected
          ? 'border-primary-500 bg-primary-50 shadow-md'
          : 'border-gray-200 bg-white hover:border-gray-300 hover:shadow-sm'
        }
      `}
      onClick={onSelect}
    >
      <div className="flex items-start justify-between mb-3">
        <div>
          <h4 className="font-semibold text-gray-900">{focusLabel}</h4>
          <p className="text-xs text-gray-500 mt-0.5">
            {FOCUS_DESCRIPTIONS[variant.focus] || ''}
          </p>
        </div>

        {variant.matchScore !== undefined && (
          <div className={`px-2 py-1 rounded-full text-sm font-medium ${getMatchScoreColor(matchScore)}`}>
            {Math.round(matchScore)}% match
          </div>
        )}
      </div>

      <div className="space-y-2 mb-4">
        <p className="text-sm font-medium text-gray-700">Key Changes:</p>
        <ul className="space-y-1">
          {variant.highlights.slice(0, 4).map((highlight, i) => (
            <li key={i} className="text-sm text-gray-600 flex items-start gap-1.5">
              <svg className="w-4 h-4 text-primary-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              <span className="line-clamp-1">{highlight}</span>
            </li>
          ))}
          {variant.highlights.length > 4 && (
            <li className="text-sm text-gray-500">
              +{variant.highlights.length - 4} more changes
            </li>
          )}
        </ul>
      </div>

      {variant.resume.summary && (
        <div className="mb-3 p-2 bg-gray-50 rounded-lg">
          <p className="text-xs text-gray-500 mb-1">New Summary:</p>
          <p className="text-sm text-gray-700 line-clamp-2">{variant.resume.summary}</p>
        </div>
      )}

      <div className="flex items-center justify-between pt-2 border-t border-gray-100">
        <span className="text-xs text-gray-400">
          {variant.resume.experience.length} positions
        </span>

        <button
          onClick={(e) => {
            e.stopPropagation();
            onSelect();
          }}
          className={`
            px-4 py-1.5 text-sm font-medium rounded-lg transition-colors
            ${isSelected
              ? 'bg-primary-600 text-white'
              : 'bg-primary-100 text-primary-700 hover:bg-primary-200'
            }
          `}
        >
          {isSelected ? 'Selected' : 'Select'}
        </button>
      </div>

      {isSelected && (
        <div className="absolute -top-2 -right-2 w-6 h-6 bg-primary-500 rounded-full flex items-center justify-center">
          <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
          </svg>
        </div>
      )}
    </div>
  );
}

import { useState } from 'react';
import { api } from '../../services';
import type { JobDescription, LLMJobParseResponse } from '../../types';
import { LLMJobResult } from './LLMJobResult';

interface JobInputProps {
  onJobParsed: (job: JobDescription, confidence: number) => void;
  disabled?: boolean;
  onEditJob?: (job: JobDescription) => void;
}

type AnalysisStep =
  | 'idle'
  | 'researching'
  | 'extracting'
  | 'analyzing'
  | 'finalizing'
  | 'complete';

const stepMessages: Record<AnalysisStep, string> = {
  idle: '',
  researching: 'Researching job posting...',
  extracting: 'Extracting requirements and skills...',
  analyzing: 'Analyzing role and responsibilities...',
  finalizing: 'Finalizing analysis...',
  complete: '',
};

export function JobInput({ onJobParsed, disabled = false, onEditJob }: JobInputProps) {
  const [url, setUrl] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [currentStep, setCurrentStep] = useState<AnalysisStep>('idle');
  const [progressMessage, setProgressMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [llmResult, setLlmResult] = useState<LLMJobParseResponse | null>(null);

  const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

  const handleAnalyze = async () => {
    if (!url.trim()) return;

    setAnalyzing(true);
    setError(null);
    setLlmResult(null);
    setCurrentStep('researching');
    setProgressMessage(stepMessages.researching);

    try {
      setCurrentStep('extracting');
      setProgressMessage(stepMessages.extracting);
      await sleep(1500);

      setCurrentStep('analyzing');
      setProgressMessage(stepMessages.analyzing);
      await sleep(1500);

      setCurrentStep('finalizing');
      setProgressMessage(stepMessages.finalizing);
      await sleep(500);

      const result = await api.parseJobWithLLM(url) as LLMJobParseResponse;
      setLlmResult(result);
      onJobParsed(result.job, result.confidence);

      if (result.confidence < 0.5) {
        setError(
          `Low confidence extraction (${Math.round(result.confidence * 100)}%). ` +
            'You may want to edit the job details manually.'
        );
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Analysis failed';
      setError(message);
    } finally {
      setAnalyzing(false);
      setCurrentStep('idle');
      setProgressMessage(null);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !disabled && !analyzing) {
      handleAnalyze();
    }
  };

  const handleAccept = () => {
    if (llmResult) {
      onJobParsed(llmResult.job, llmResult.confidence);
    }
  };

  const handleEdit = () => {
    if (llmResult && onEditJob) {
      onEditJob(llmResult.job);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="https://job-boards.greenhouse.io/company/jobs/123"
          disabled={disabled || analyzing}
          className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
        />
        <button
          onClick={handleAnalyze}
          disabled={disabled || analyzing || !url.trim()}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {analyzing ? (
            <>
              <span className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
              Analyzing...
            </>
          ) : (
            'Analyze URL'
          )}
        </button>
      </div>

      {analyzing && progressMessage && (
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <div className="flex items-center gap-3">
            <div className="animate-spin h-5 w-5 border-2 border-blue-600 border-t-transparent rounded-full" />
            <div>
              <p className="font-medium text-blue-900">{progressMessage}</p>
              <p className="text-sm text-blue-700">AI is analyzing this job posting</p>
            </div>
          </div>
          <div className="mt-3 flex gap-1">
            {(['researching', 'extracting', 'analyzing', 'finalizing'] as AnalysisStep[]).map((step, i) => (
              <div
                key={step}
                className={`h-1 flex-1 rounded ${
                  currentStep === step
                    ? 'bg-blue-600'
                    : ['researching', 'extracting', 'analyzing', 'finalizing'].indexOf(currentStep) > i
                    ? 'bg-blue-300'
                    : 'bg-gray-200'
                }`}
              />
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {llmResult && (
        <div className="max-h-[calc(100vh-300px)] overflow-y-auto">
          <LLMJobResult
            job={llmResult.job}
            confidence={llmResult.confidence}
            notes={llmResult.ai_notes}
            onAccept={handleAccept}
            onEdit={handleEdit}
          />
        </div>
      )}

      {!analyzing && !llmResult && (
        <p className="text-xs text-gray-500">
          Paste a job posting URL and click Analyze. AI will research the page and extract job details.
        </p>
      )}
    </div>
  );
}

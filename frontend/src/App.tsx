import { useEffect, useState, useCallback } from 'react';
import { AppLayout } from './components/layout';
import { ResumePreview } from './components/resume';
import { JobInput, JobPreview, JobList, EditJobModal, ResumesTab } from './components/job';
import { VariantCarousel } from './components/carousel';
import { DocumentUpload, DocumentList } from './components/documents';
import { ChatPanel } from './components/chat';
import { ExportMenu } from './components/export';
import { api } from './services';
import { useSettingsStore, useResumeStore, useDocumentStore } from './stores';
import type { JobDescription, LLMProvider, LLMStatus, ModelInfo, ResumeVariant } from './types';

const MIN_PREVIEW_WIDTH = 200;
const MAX_PREVIEW_WIDTH = 800;
const DEFAULT_PREVIEW_WIDTH = 400;

function App() {
  const [backendStatus, setBackendStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [providers, setProviders] = useState<LLMStatus[]>([]);
  const [loadingModels, setLoadingModels] = useState(false);
  const [selectedResumeId] = useState<string | undefined>();
  const [selectedTemplateId] = useState('ats_classic');
  const [parsedJob, setParsedJob] = useState<JobDescription | null>(null);
  const [jobConfidence, setJobConfidence] = useState<number>(0);
  const [generating, setGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);
  const [masterResumeId, setMasterResumeId] = useState<string | null>(null);
  const [showDocuments, setShowDocuments] = useState(false);
  const [previewWidth, setPreviewWidth] = useState(DEFAULT_PREVIEW_WIDTH);

  useEffect(() => {
    const saved = localStorage.getItem('resumePreviewWidth');
    if (saved) {
      const parsed = parseInt(saved, 10);
      if (parsed >= MIN_PREVIEW_WIDTH && parsed <= MAX_PREVIEW_WIDTH) {
        setPreviewWidth(parsed);
      }
    }
  }, []);

  useEffect(() => {
    localStorage.setItem('resumePreviewWidth', previewWidth.toString());
  }, [previewWidth]);

  const {
    selectedProvider,
    selectedModel,
    availableModels,
    setProvider,
    setModel,
    setAvailableModels,
  } = useSettingsStore();

  const {
    currentVariants,
    selectedVariantIndex,
    setVariants: setStoreVariants,
    selectVariant,
    nextVariant,
    prevVariant,
  } = useResumeStore();

  const { selectedDocumentIds } = useDocumentStore();

  useEffect(() => {
    const checkBackend = async () => {
      try {
        await api.health();
        setBackendStatus('online');
      } catch {
        setBackendStatus('offline');
      }
    };

    checkBackend();
    const interval = setInterval(checkBackend, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (backendStatus === 'online') {
      fetchProviders();
      fetchMasterResume();
    }
  }, [backendStatus]);

  useEffect(() => {
    if (backendStatus === 'online' && selectedProvider) {
      fetchModels(selectedProvider);
    }
  }, [selectedProvider, backendStatus]);

  const fetchProviders = async () => {
    try {
      const data = await api.listProviders();
      setProviders(data as LLMStatus[]);
    } catch (error) {
      console.error('Failed to fetch providers:', error);
    }
  };

  const fetchModels = async (provider: LLMProvider) => {
    setLoadingModels(true);
    try {
      const models = (await api.listModels(provider)) as ModelInfo[];
      setAvailableModels(models);
      if (models.length > 0 && !models.find((m) => m.id === selectedModel)) {
        setModel(models[0].id);
      }
    } catch (error) {
      console.error('Failed to fetch models:', error);
      setAvailableModels([]);
    } finally {
      setLoadingModels(false);
    }
  };

  const fetchMasterResume = async () => {
    try {
      const master = (await api.getMasterResume()) as { id: string } | null;
      if (master) {
        setMasterResumeId(master.id);
      }
    } catch (error) {
      console.error('Failed to fetch master resume:', error);
    }
  };

  const handleProviderChange = (newProvider: LLMProvider) => {
    setProvider(newProvider);
  };

  const handleModelChange = (modelId: string) => {
    setModel(modelId);
  };

  const handleJobParsed = (job: JobDescription, confidence: number) => {
    setParsedJob(job);
    setJobConfidence(confidence);
  };

  const handleGenerate = async () => {
    if (!masterResumeId || !parsedJob || !selectedModel || !selectedProvider) {
      return;
    }

    setGenerating(true);
    setGenerationError(null);

    try {
      const response = await api.generateVariants({
        master_resume_id: masterResumeId,
        job_id: parsedJob.id,
        document_ids: selectedDocumentIds,
        llm_provider: selectedProvider,
        model: selectedModel,
        num_variants: 3,
        temperature: 0.7,
      }) as any;

      const generatedVariants = response.variants;
      setStoreVariants(generatedVariants);
      selectVariant(0);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to generate variants';
      setGenerationError(message);
    } finally {
      setGenerating(false);
    }
  };

  const handleVariantSelect = useCallback((index: number) => {
    selectVariant(index);
  }, [selectVariant]);

  const handleNextVariant = useCallback(() => {
    nextVariant();
  }, [nextVariant]);

  const handlePrevVariant = useCallback(() => {
    prevVariant();
  }, [prevVariant]);

  const selectedVariant = currentVariants[selectedVariantIndex];

  return (
    <AppLayout
      previewWidth={previewWidth}
      onWidthChange={setPreviewWidth}
      leftContent={
        <div className="h-full flex flex-col">
          <div className="flex-1 overflow-hidden">
            <ResumePreview
              resumeId={selectedVariant?.resume?.id || selectedResumeId}
              templateId={selectedTemplateId}
              showSampleOnEmpty={backendStatus === 'online'}
            />
          </div>
          {selectedVariant && (
            <div className="p-4 border-t border-gray-200 bg-white">
              <ExportMenu
                resumeId={selectedVariant.id}
                resumeName={selectedVariant.resume.name}
                disabled={backendStatus !== 'online'}
              />
            </div>
          )}
        </div>
      }
      centerContent={
        <MainContent
          backendStatus={backendStatus}
          parsedJob={parsedJob}
          jobConfidence={jobConfidence}
          onJobParsed={handleJobParsed}
          providers={providers}
          selectedProvider={selectedProvider}
          selectedModel={selectedModel}
          availableModels={availableModels}
          loadingModels={loadingModels}
          onProviderChange={handleProviderChange}
          onModelChange={handleModelChange}
          generating={generating}
          generationError={generationError}
          variants={currentVariants}
          selectedVariantIndex={selectedVariantIndex}
          onVariantSelect={handleVariantSelect}
          onNextVariant={handleNextVariant}
          onPrevVariant={handlePrevVariant}
          onGenerate={handleGenerate}
          showDocuments={showDocuments}
          onToggleDocuments={() => setShowDocuments(!showDocuments)}
        />
      }
      bottomContent={
        currentVariants.length > 0 && selectedVariant ? (
          <ChatPanel
            variantId={selectedVariant.id}
            jobId={parsedJob?.id || ''}
            llmProvider={selectedProvider}
            model={selectedModel}
            onResumeUpdated={() => {
              fetchMasterResume();
            }}
          />
        ) : (
          <ChatPlaceholder enabled={currentVariants.length > 0} />
        )
      }
    />
  );
}

interface MainContentProps {
  backendStatus: 'checking' | 'online' | 'offline';
  parsedJob: JobDescription | null;
  jobConfidence: number;
  onJobParsed: (job: JobDescription, confidence: number) => void;
  providers: LLMStatus[];
  selectedProvider: LLMProvider;
  selectedModel: string;
  availableModels: ModelInfo[];
  loadingModels: boolean;
  onProviderChange: (provider: LLMProvider) => void;
  onModelChange: (model: string) => void;
  generating: boolean;
  generationError: string | null;
  variants: ResumeVariant[];
  selectedVariantIndex: number;
  onVariantSelect: (index: number) => void;
  onNextVariant: () => void;
  onPrevVariant: () => void;
  onGenerate: () => void;
  showDocuments: boolean;
  onToggleDocuments: () => void;
}

function MainContent({
  backendStatus,
  parsedJob,
  jobConfidence,
  onJobParsed,
  providers,
  selectedProvider,
  selectedModel,
  availableModels,
  loadingModels,
  onProviderChange,
  onModelChange,
  generating,
  generationError,
  variants,
  selectedVariantIndex,
  onVariantSelect,
  onNextVariant,
  onPrevVariant,
  onGenerate,
  showDocuments,
  onToggleDocuments,
}: MainContentProps) {
  const [activeTab, setActiveTab] = useState<'new-job' | 'saved-jobs' | 'resumes'>('new-job');
  const [editingJob, setEditingJob] = useState<JobDescription | null>(null);
  const providerInfo = providers.find((p) => p.provider === selectedProvider);
  const isProviderAvailable = providerInfo?.available ?? false;
  const canGenerate = backendStatus === 'online' && selectedModel && parsedJob;

  const handleSelectJob = (job: JobDescription) => {
    onJobParsed(job, 0.85);
    setActiveTab('new-job');
  };

  const handleSaveJob = async (job: JobDescription) => {
    await api.updateJob(job.id, job);
    if (parsedJob?.id === job.id) {
      onJobParsed(job, 0.85);
    }
  };

  return (
    <div className="w-full max-w-2xl mx-auto h-full flex flex-col">
      <div className="flex-shrink-0 mb-4 flex items-center gap-2 text-sm">
        <span
          className={`w-2 h-2 rounded-full ${
            backendStatus === 'online'
              ? 'bg-green-500'
              : backendStatus === 'offline'
              ? 'bg-red-500'
              : 'bg-yellow-500'
          }`}
        />
        <span className="text-gray-600">
          Backend: {backendStatus === 'checking' ? 'Connecting...' : backendStatus}
        </span>
      </div>

      <div className="flex border-b mb-4 flex-shrink-0">
        <button
          onClick={() => setActiveTab('new-job')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition-colors ${
            activeTab === 'new-job'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          New Job
        </button>
        <button
          onClick={() => setActiveTab('saved-jobs')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition-colors ${
            activeTab === 'saved-jobs'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Saved Jobs
        </button>
        <button
          onClick={() => setActiveTab('resumes')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition-colors ${
            activeTab === 'resumes'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Resumes
        </button>
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        {activeTab === 'new-job' && (
          <>
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Enter Job URL</h3>
              <JobInput
                onJobParsed={onJobParsed}
                disabled={backendStatus !== 'online'}
                onEditJob={setEditingJob}
              />
            </div>

            {parsedJob && (
              <div className="mb-6">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-lg font-semibold text-gray-900">Parsed Job</h3>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setEditingJob(parsedJob)}
                      className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                    >
                      Edit
                    </button>
                    <span
                      className={`text-xs px-2 py-1 rounded ${
                        jobConfidence >= 0.7
                          ? 'bg-green-100 text-green-700'
                          : jobConfidence >= 0.4
                          ? 'bg-amber-100 text-amber-700'
                          : 'bg-red-100 text-red-700'
                      }`}
                    >
                      {Math.round(jobConfidence * 100)}% confidence
                    </span>
                  </div>
                </div>
                <JobPreview job={parsedJob} />
              </div>
            )}
          </>
        )}

        {activeTab === 'saved-jobs' && (
          <JobList
            onSelectJob={handleSelectJob}
            onEditJob={(job) => setEditingJob(job)}
          />
        )}

        {activeTab === 'resumes' && (
          <ResumesTab />
        )}
      </div>

      {variants.length > 0 && (
        <div className="mb-6">
          <VariantCarousel
            variants={variants}
            selectedIndex={selectedVariantIndex}
            onSelect={onVariantSelect}
            onNext={onNextVariant}
            onPrev={onPrevVariant}
          />
        </div>
      )}

      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
        <button
          onClick={onToggleDocuments}
          className="flex items-center gap-2 text-sm text-gray-700 hover:text-gray-900"
        >
          <svg className={`w-4 h-4 transition-transform ${showDocuments ? 'rotate-90' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
          Reference Documents
        </button>

        {showDocuments && (
          <div className="mt-4 pt-4 border-t border-gray-100">
            <DocumentUpload />
            <div className="mt-4">
              <DocumentList selectable onDocumentClick={() => {}} />
            </div>
          </div>
        )}
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">LLM Settings</h3>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Provider</label>
            <select
              value={selectedProvider}
              onChange={(e) => onProviderChange(e.target.value as LLMProvider)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="opencode-zen">OpenCode Zen (Free)</option>
              <option value="openrouter">OpenRouter</option>
              <option value="opencode">OpenCode CLI</option>
              <option value="claude_code">Claude Code CLI</option>
            </select>
            {providerInfo && !isProviderAvailable && (
              <p className="mt-1 text-xs text-amber-600">
                {providerInfo.error || 'Provider not configured'}
              </p>
            )}
            {isProviderAvailable && (
              <p className="mt-1 text-xs text-green-600">Available</p>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Model</label>
            <select
              value={selectedModel}
              onChange={(e) => onModelChange(e.target.value)}
              disabled={loadingModels || availableModels.length === 0}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:bg-gray-100"
            >
              {loadingModels ? (
                <option>Loading models...</option>
              ) : availableModels.length === 0 ? (
                <option>No models available</option>
              ) : (
                availableModels.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name}
                    {(model.cost_per_1k_input ?? model.costPer1kInput) === 0 ? ' (Free)' : ''}
                  </option>
                ))
              )}
            </select>
            {selectedModel && availableModels.length > 0 && (
              <ModelDetails model={availableModels.find((m) => m.id === selectedModel)} />
            )}
          </div>
        </div>
      </div>

      {generationError && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{generationError}</p>
        </div>
      )}

      <button
        onClick={onGenerate}
        disabled={!canGenerate || generating}
        className="w-full py-3 bg-primary-600 text-white rounded-lg font-semibold hover:bg-primary-700 disabled:opacity-50 flex items-center justify-center gap-2"
      >
        {generating ? (
          <>
            <span className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full" />
            Generating...
          </>
        ) : (
          'Generate Resume Variants'
        )}
      </button>

      {editingJob && (
        <EditJobModal
          job={editingJob}
          onSave={handleSaveJob}
          onClose={() => setEditingJob(null)}
        />
      )}
    </div>
  );
}

function ModelDetails({ model }: { model: ModelInfo | undefined }) {
  if (!model) return null;

  const contextLength = model.context_length || model.contextLength;
  const costPer1kInput = model.cost_per_1k_input ?? model.costPer1kInput;

  return (
    <div className="mt-1 text-xs text-gray-500">
      {contextLength && (
        <span>{(contextLength / 1000).toFixed(0)}k context</span>
      )}
      {costPer1kInput !== undefined && costPer1kInput > 0 && (
        <span className="ml-2">
          ${costPer1kInput.toFixed(4)}/1k tokens
        </span>
      )}
      {model.description && (
        <p className="mt-0.5 truncate" title={model.description}>
          {model.description}
        </p>
      )}
    </div>
  );
}

function ChatPlaceholder({ enabled }: { enabled: boolean }) {
  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 overflow-auto p-4">
        <div className="flex items-center justify-center h-full text-gray-400 text-sm">
          {enabled
            ? 'Select a variant to start refining via chat'
            : 'Chat will be enabled after generating resume variants'}
        </div>
      </div>
      <div className="p-4 border-t border-gray-100">
        <div className="flex gap-2">
          <input
            type="text"
            placeholder={enabled ? 'Type a message to refine the resume...' : 'Type a message to refine the resume...'}
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            disabled={!enabled}
          />
          <button
            className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium disabled:opacity-50"
            disabled={!enabled}
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}

export default App;

import { useEffect, useCallback } from 'react';
import type { ResumeVariant } from '../../types';
import { VariantCard } from './VariantCard';

interface VariantCarouselProps {
  variants: ResumeVariant[];
  selectedIndex: number;
  onSelect: (index: number) => void;
  onNext: () => void;
  onPrev: () => void;
}

export function VariantCarousel({
  variants,
  selectedIndex,
  onSelect,
  onNext,
  onPrev,
}: VariantCarouselProps) {
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'ArrowLeft') {
        onPrev();
      } else if (e.key === 'ArrowRight') {
        onNext();
      } else if (e.key >= '1' && e.key <= String(variants.length)) {
        onSelect(parseInt(e.key) - 1);
      }
    },
    [variants.length, onSelect, onNext, onPrev]
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  if (variants.length === 0) {
    return null;
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-900">
          Resume Variants
        </h3>
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-500">
            {selectedIndex + 1} of {variants.length}
          </span>
          <div className="flex gap-1">
            {variants.map((_, i) => (
              <button
                key={i}
                onClick={() => onSelect(i)}
                className={`w-2 h-2 rounded-full transition-colors ${
                  i === selectedIndex
                    ? 'bg-primary-600'
                    : 'bg-gray-300 hover:bg-gray-400'
                }`}
                aria-label={`Go to variant ${i + 1}`}
              />
            ))}
          </div>
        </div>
      </div>

      <div className="relative">
        <div className="overflow-x-auto pb-4 -mx-4 px-4">
          <div className="flex gap-4 min-w-max">
            {variants.map((variant, index) => (
              <div
                key={variant.id}
                className={`
                  w-80 flex-shrink-0 transition-opacity
                  ${index === selectedIndex ? 'opacity-100' : 'opacity-60'}
                `}
                onClick={() => onSelect(index)}
              >
                <VariantCard
                  variant={variant}
                  isSelected={index === selectedIndex}
                  onSelect={() => onSelect(index)}
                />
              </div>
            ))}
          </div>
        </div>

        {variants.length > 1 && (
          <>
            <button
              onClick={onPrev}
              className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-2 w-10 h-10 bg-white border border-gray-200 rounded-full shadow-sm flex items-center justify-center hover:bg-gray-50 transition-colors z-10"
              aria-label="Previous variant"
            >
              <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>

            <button
              onClick={onNext}
              className="absolute right-0 top-1/2 -translate-y-1/2 translate-x-2 w-10 h-10 bg-white border border-gray-200 rounded-full shadow-sm flex items-center justify-center hover:bg-gray-50 transition-colors z-10"
              aria-label="Next variant"
            >
              <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </>
        )}
      </div>

      <div className="text-xs text-gray-500 text-center">
        Use arrow keys or click to navigate. Press 1-{variants.length} to select directly.
      </div>
    </div>
  );
}

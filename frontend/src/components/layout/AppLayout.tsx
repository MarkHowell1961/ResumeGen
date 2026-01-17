import type { ReactNode } from 'react';
import { LeftPanel } from './LeftPanel';
import { CenterPanel } from './CenterPanel';
import { BottomPanel } from './BottomPanel';

interface AppLayoutProps {
  leftContent?: ReactNode;
  centerContent?: ReactNode;
  bottomContent?: ReactNode;
  previewWidth?: number;
  onWidthChange?: (width: number) => void;
}

export function AppLayout({
  leftContent,
  centerContent,
  bottomContent,
  previewWidth = 320,
  onWidthChange,
}: AppLayoutProps) {
  return (
    <div className="h-screen w-full flex flex-col bg-gray-50">
      <div className="flex-1 flex min-h-0">
        <LeftPanel width={previewWidth}>{leftContent}</LeftPanel>

        <div
          className="w-1 flex-shrink-0 cursor-col-resize bg-gradient-to-b from-gray-200 via-gray-400 to-gray-200 hover:bg-blue-500 transition-colors duration-150 flex items-center justify-center group"
          onMouseDown={(e) => {
            e.preventDefault();
            const startX = e.clientX;
            const startWidth = previewWidth;

            const handleMouseMove = (e: MouseEvent) => {
              const deltaX = e.clientX - startX;
              const newWidth = Math.max(200, Math.min(800, startWidth + deltaX));
              onWidthChange?.(newWidth);
            };

            const handleMouseUp = () => {
              document.removeEventListener('mousemove', handleMouseMove);
              document.removeEventListener('mouseup', handleMouseUp);
              document.body.style.cursor = '';
              document.body.style.userSelect = '';
            };

            document.addEventListener('mousemove', handleMouseMove);
            document.addEventListener('mouseup', handleMouseUp);
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
          }}
          title="Drag to resize preview"
        >
          <div className="flex flex-col gap-1 opacity-50 group-hover:opacity-100 transition-opacity">
            <div className="w-0.5 h-1 bg-gray-400 rounded" />
            <div className="w-0.5 h-1 bg-gray-400 rounded" />
            <div className="w-0.5 h-1 bg-gray-400 rounded" />
          </div>
        </div>

        <CenterPanel>{centerContent}</CenterPanel>
      </div>

      <BottomPanel>{bottomContent}</BottomPanel>
    </div>
  );
}

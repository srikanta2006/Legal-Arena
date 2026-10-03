"use client";

import React, { useState } from 'react';
import CaseForm from '@/components/CaseForm';
import DebateView from '@/components/DebateView';
import { Case } from '@/types';

export default function Home() {
  const [activeCase, setActiveCase] = useState<Case | null>(null);

  return (
    <div className="min-h-screen bg-gray-100 dark:bg-black font-[family-name:var(--font-geist-sans)]">
      
      {/* Header */}
      <header className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 shadow-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-purple-600 rounded-lg shadow-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
              </svg>
            </div>
            <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-purple-600">
              LegalArena
            </h1>
          </div>
          <div className="text-sm font-medium text-gray-500 dark:text-gray-400">
            Adversarial Legal Reasoning
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {!activeCase ? (
          <div className="mt-12 transition-all duration-500 ease-in-out transform translate-y-0 opacity-100">
            <CaseForm onSubmit={(c) => setActiveCase(c)} />
          </div>
        ) : (
          <div className="transition-all duration-500 ease-in-out transform translate-y-0 opacity-100 animate-in slide-in-from-bottom-8">
            <DebateView caseId={activeCase.case_id} onReset={() => setActiveCase(null)} />
          </div>
        )}
      </main>

    </div>
  );
}

import React, { useState } from 'react';
import { CaseCreate, Case } from '@/types';

interface CaseFormProps {
  onSubmit: (caseData: Case) => void;
}

export default function CaseForm({ onSubmit }: CaseFormProps) {
  const [formData, setFormData] = useState<CaseCreate>({
    title: '',
    facts: '',
    legal_question: '',
    jurisdiction: 'India',
    applicable_laws: ['']
  });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/cases', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
      });
      if (response.ok) {
        const data = await response.json();
        onSubmit(data);
      } else {
        console.error('Failed to create case');
      }
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 bg-white dark:bg-gray-800 p-8 rounded-2xl shadow-xl max-w-2xl mx-auto border border-gray-100 dark:border-gray-700">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Initialize Legal Debate</h2>
        <p className="text-gray-500 dark:text-gray-400 mt-2">Enter the details of the case to begin the adversarial simulation.</p>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Case Title</label>
        <input
          required
          type="text"
          className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white transition-all"
          value={formData.title}
          onChange={e => setFormData({...formData, title: e.target.value})}
          placeholder="e.g. State vs. John Doe"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Case Facts</label>
        <textarea
          required
          rows={4}
          className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white transition-all resize-none"
          value={formData.facts}
          onChange={e => setFormData({...formData, facts: e.target.value})}
          placeholder="Describe the facts of the case in detail..."
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Legal Question</label>
        <input
          required
          type="text"
          className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white transition-all"
          value={formData.legal_question}
          onChange={e => setFormData({...formData, legal_question: e.target.value})}
          placeholder="e.g. Does the act constitute theft under IPC 378?"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Jurisdiction</label>
          <input
            required
            type="text"
            className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white transition-all"
            value={formData.jurisdiction}
            onChange={e => setFormData({...formData, jurisdiction: e.target.value})}
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Applicable Laws</label>
          <input
            required
            type="text"
            className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white transition-all"
            value={formData.applicable_laws.join(', ')}
            onChange={e => setFormData({...formData, applicable_laws: e.target.value.split(',').map(s => s.trim())})}
            placeholder="e.g. IPC, CrPC"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={loading}
        className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors duration-200 ease-in-out disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
      >
        {loading ? (
          <>
            <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <span>Starting Debate...</span>
          </>
        ) : (
          <span>Commence Trial</span>
        )}
      </button>
    </form>
  );
}

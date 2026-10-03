import React from 'react';
import { DebateMessage } from '@/types';

export default function MessageBubble({ message }: { message: DebateMessage }) {
  const isProsecution = message.role === 'prosecution';
  const isDefence = message.role === 'defence';
  const isJudge = message.role === 'judge';
  const isSystem = message.role === 'system';

  let containerClass = "flex w-full my-4 ";
  if (isProsecution) containerClass += "justify-start";
  else if (isDefence) containerClass += "justify-end";
  else containerClass += "justify-center";

  let bubbleClass = "max-w-3xl rounded-2xl p-6 shadow-md ";
  if (isProsecution) bubbleClass += "bg-blue-50 dark:bg-blue-900/20 border border-blue-100 dark:border-blue-800 rounded-tl-none";
  else if (isDefence) bubbleClass += "bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-100 dark:border-emerald-800 rounded-tr-none";
  else if (isJudge) bubbleClass += "bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 text-center w-full max-w-4xl";
  else bubbleClass = "text-center text-gray-400 text-sm my-2";

  if (isSystem) {
    return <div className={containerClass}><div className={bubbleClass}>{message.content}</div></div>;
  }

  return (
    <div className={containerClass}>
      <div className={bubbleClass}>
        <div className="flex items-center space-x-2 mb-3">
          <div className={`font-bold uppercase tracking-wider text-xs px-2 py-1 rounded-full ${
            isProsecution ? "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300" :
            isDefence ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-900 dark:text-emerald-300" :
            "bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300"
          }`}>
            {message.role}
          </div>
          <span className="text-xs text-gray-400">
            {message.timestamp.toLocaleTimeString()}
          </span>
        </div>

        <div className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap leading-relaxed">
          {message.content}
          {message.is_streaming && (
            <span className="inline-block w-2 h-4 ml-1 bg-gray-400 dark:bg-gray-500 animate-pulse"></span>
          )}
        </div>

        {message.details && (
          <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700/50">
            {isJudge && message.details.scores && (
              <div className="grid grid-cols-2 gap-4 text-sm mb-4">
                <div className="bg-white dark:bg-gray-800 p-3 rounded-lg shadow-sm border border-gray-100 dark:border-gray-700">
                  <div className="font-semibold text-blue-600 dark:text-blue-400 mb-2">Prosecution Scores</div>
                  <div>Legal Validity: {message.details.scores.prosecution.legal_validity}/10</div>
                  <div>Logical Coherence: {message.details.scores.prosecution.logical_coherence}/10</div>
                  <div>Precedent: {message.details.scores.prosecution.precedent_support}/10</div>
                </div>
                <div className="bg-white dark:bg-gray-800 p-3 rounded-lg shadow-sm border border-gray-100 dark:border-gray-700">
                  <div className="font-semibold text-emerald-600 dark:text-emerald-400 mb-2">Defence Scores</div>
                  <div>Legal Validity: {message.details.scores.defence.legal_validity}/10</div>
                  <div>Logical Coherence: {message.details.scores.defence.logical_coherence}/10</div>
                  <div>Precedent: {message.details.scores.defence.precedent_support}/10</div>
                </div>
              </div>
            )}
            
            {isJudge && message.details.questions && message.details.questions.length > 0 && (
              <div className="text-sm bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 p-3 rounded-lg mb-4 text-yellow-800 dark:text-yellow-300">
                <span className="font-bold block mb-1">Judge's Questions:</span>
                <ul className="list-disc pl-4 space-y-1">
                  {message.details.questions.map((q: string, i: number) => <li key={i}>{q}</li>)}
                </ul>
              </div>
            )}

            {isJudge && message.details.verdict && (
              <div className="text-center p-6 bg-gradient-to-r from-purple-600 to-indigo-600 text-white rounded-xl shadow-lg mt-6">
                <h3 className="text-2xl font-bold uppercase tracking-widest mb-2">Final Verdict</h3>
                <div className="text-3xl font-black mb-4">{message.details.verdict}</div>
                <div className="text-purple-100 text-sm leading-relaxed mb-4">{message.details.legal_reasoning}</div>
                <div className="bg-black/20 p-3 rounded-lg">
                  <span className="font-bold text-purple-200 block mb-1">What Turned The Case:</span>
                  <span className="italic">{message.details.what_turned_the_case}</span>
                </div>
              </div>
            )}

            {(isProsecution || isDefence) && message.details.sources && message.details.sources.length > 0 && (
              <div className="text-xs text-gray-500 dark:text-gray-400">
                <span className="font-semibold text-gray-700 dark:text-gray-300">Sources Cited: </span>
                {message.details.sources.map((s: any, i: number) => (
                  <span key={i} className="inline-block bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded mr-2 mb-2 border border-gray-200 dark:border-gray-700">
                    {s.case_name} ({s.citation})
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

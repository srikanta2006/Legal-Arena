import React from 'react';

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-8 relative overflow-hidden">
      {/* Background ambient lighting */}
      <div className="absolute top-[-10%] left-[-10%] w-96 h-96 bg-blue-900/30 rounded-full blur-3xl" />
      <div className="absolute bottom-[-10%] right-[-10%] w-96 h-96 bg-purple-900/30 rounded-full blur-3xl" />
      
      <div className="z-10 flex flex-col items-center max-w-4xl w-full">
        {/* Header Section */}
        <div className="text-center space-y-6 mb-16 animate-fade-in-up">
          <div className="inline-flex items-center justify-center p-2 bg-slate-800/50 rounded-2xl border border-slate-700/50 backdrop-blur-sm mb-4">
            <span className="px-3 py-1 bg-blue-500/10 text-blue-400 rounded-xl text-sm font-medium tracking-wide">
              Moot Court Prototype
            </span>
          </div>
          <h1 className="text-6xl font-extrabold tracking-tight bg-gradient-to-r from-blue-400 via-indigo-300 to-purple-400 bg-clip-text text-transparent">
            LegalArena
          </h1>
          <p className="text-xl text-slate-400 max-w-2xl mx-auto leading-relaxed">
            An adversarial multi-agent legal reasoning system for automated argumentation, precedent retrieval, and judicial verdict generation.
          </p>
        </div>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full">
          {/* Prosecution */}
          <div className="group p-6 rounded-2xl bg-slate-900/40 border border-slate-800 backdrop-blur-md hover:bg-slate-800/60 transition-all duration-300 hover:scale-105 hover:shadow-2xl hover:shadow-blue-900/20">
            <div className="w-12 h-12 rounded-xl bg-blue-500/10 flex items-center justify-center mb-4 border border-blue-500/20 group-hover:border-blue-500/40 transition-colors">
              <svg className="w-6 h-6 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
              </svg>
            </div>
            <h3 className="text-xl font-bold mb-2 text-slate-200">Prosecution</h3>
            <p className="text-slate-400 text-sm leading-relaxed">Constructs offensive arguments and retrieves supporting legal authorities.</p>
          </div>

          {/* Judge */}
          <div className="group p-6 rounded-2xl bg-slate-900/40 border border-slate-800 backdrop-blur-md hover:bg-slate-800/60 transition-all duration-300 hover:scale-105 hover:shadow-2xl hover:shadow-purple-900/20 relative mt-4 md:-mt-8">
            <div className="absolute inset-0 bg-gradient-to-b from-purple-500/5 to-transparent rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity" />
            <div className="w-12 h-12 rounded-xl bg-purple-500/10 flex items-center justify-center mb-4 border border-purple-500/20 group-hover:border-purple-500/40 transition-colors relative z-10">
              <svg className="w-6 h-6 text-purple-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
            </div>
            <h3 className="text-xl font-bold mb-2 text-slate-200 relative z-10">Judge</h3>
            <p className="text-slate-400 text-sm leading-relaxed relative z-10">Evaluates adversarial debate, scores arguments, and issues a final verdict.</p>
          </div>

          {/* Defence */}
          <div className="group p-6 rounded-2xl bg-slate-900/40 border border-slate-800 backdrop-blur-md hover:bg-slate-800/60 transition-all duration-300 hover:scale-105 hover:shadow-2xl hover:shadow-indigo-900/20">
            <div className="w-12 h-12 rounded-xl bg-indigo-500/10 flex items-center justify-center mb-4 border border-indigo-500/20 group-hover:border-indigo-500/40 transition-colors">
              <svg className="w-6 h-6 text-indigo-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
            </div>
            <h3 className="text-xl font-bold mb-2 text-slate-200">Defence</h3>
            <p className="text-slate-400 text-sm leading-relaxed">Formulates defensive legal arguments and finds exculpatory precedents.</p>
          </div>
        </div>
        
        {/* Call to Action */}
        <div className="mt-16 flex flex-col sm:flex-row gap-4">
          <button className="px-8 py-4 bg-slate-100 text-slate-900 font-semibold rounded-xl hover:bg-white transition-colors shadow-xl shadow-white/10 hover:shadow-white/20 active:scale-95">
            Initialize Courtroom
          </button>
          <button className="px-8 py-4 bg-slate-800/50 text-slate-200 font-semibold rounded-xl border border-slate-700 hover:bg-slate-800 transition-colors active:scale-95 backdrop-blur-sm">
            View Benchmarks
          </button>
        </div>
      </div>
    </main>
  );
}

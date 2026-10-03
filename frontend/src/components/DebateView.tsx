import React, { useEffect, useState, useRef } from 'react';
import { DebateMessage, StreamEvent } from '@/types';
import MessageBubble from './MessageBubble';

export default function DebateView({ caseId, onReset }: { caseId: string, onReset: () => void }) {
  const [messages, setMessages] = useState<DebateMessage[]>([]);
  const [isDebating, setIsDebating] = useState(true);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Scroll to bottom when messages change
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  useEffect(() => {
    setMessages([{
      id: 'init',
      role: 'system',
      content: 'Connecting to courtroom...',
      timestamp: new Date()
    }]);

    const eventSource = new EventSource(`http://localhost:8000/api/debate/stream/${caseId}?max_rounds=3`);

    eventSource.onmessage = (event) => {
      const data: StreamEvent = JSON.parse(event.data);
      
      const newTimestamp = new Date();
      
      setMessages(prev => {
        let newMessages = [...prev];
        
        // Remove 'Connecting' system message if present
        if (newMessages.length === 1 && newMessages[0].id === 'init') {
          newMessages = [];
        }

        switch (data.event) {
          case 'case_started':
            newMessages.push({
              id: Date.now().toString(),
              role: 'system',
              content: `Trial commenced. Case ID: ${data.case_id}`,
              timestamp: newTimestamp
            });
            break;
            
          case 'round_started':
            newMessages.push({
              id: Date.now().toString(),
              role: 'system',
              content: `--- ROUND ${data.round_number} ---`,
              timestamp: newTimestamp
            });
            break;

          case 'token':
            // 'token' event sends raw JSON chunks of the structured output.
            // We append this to the current active message for the node.
            if (data.node) {
              setMessages(prev => {
                const newMessages = [...prev];
                const activeRole = data.node === 'prosecution' ? 'prosecution' : data.node === 'defence' ? 'defence' : data.node === 'final_verdict' ? 'judge' : 'judge';
                
                // Find if there's an active message for this role that hasn't been completed
                // We'll create a temporary active message if it doesn't exist
                let activeMsg = newMessages.find(m => m.role === activeRole && m.is_streaming);
                
                if (!activeMsg) {
                  activeMsg = {
                    id: `streaming-${activeRole}`,
                    role: activeRole,
                    content: '',
                    timestamp: newTimestamp,
                    is_streaming: true
                  };
                  newMessages.push(activeMsg);
                }
                
                // For OpenAI structured output, the token is a JSON string chunk.
                // We'll just accumulate it in raw format for now.
                // Or try to strip out common json structural characters so it looks better?
                // Realistically, the structured output might look like {"argument": "The defendant...
                // We'll just append it to a raw_buffer.
                activeMsg.raw_buffer = (activeMsg.raw_buffer || '') + data.data;
                
                // Extremely basic parsing to extract the 'argument' string as it types
                // We look for everything after "argument":" or "argument": "
                const argumentMatch = activeMsg.raw_buffer.match(/"(?:argument|observations|verdict)"\s*:\s*"([^]*)/);
                if (argumentMatch) {
                   // Clean up escaped quotes or ends of json
                   let cleanText = argumentMatch[1].replace(/\\n/g, '\n').replace(/\\"/g, '"');
                   // If it hits the end of the argument string, it might have trailing quotes
                   cleanText = cleanText.replace(/".*$/, '');
                   activeMsg.content = cleanText;
                }
                
                return newMessages;
              });
            }
            break;

          case 'prosecution_completed':
            if (data.data?.prosecution_argument) {
              setMessages(prev => {
                const filtered = prev.filter(m => !(m.role === 'prosecution' && m.is_streaming));
                filtered.push({
                  id: Date.now().toString(),
                  role: 'prosecution',
                  content: data.data.prosecution_argument,
                  timestamp: newTimestamp,
                  details: { sources: data.data.prosecution_sources }
                });
                return filtered;
              });
            }
            break;

          case 'defence_completed':
            if (data.data?.defence_argument) {
              setMessages(prev => {
                const filtered = prev.filter(m => !(m.role === 'defence' && m.is_streaming));
                filtered.push({
                  id: Date.now().toString(),
                  role: 'defence',
                  content: data.data.defence_argument,
                  timestamp: newTimestamp,
                  details: { sources: data.data.defence_sources }
                });
                return filtered;
              });
            }
            break;

          case 'judge_completed':
            if (data.data?.judge_observations) {
              setMessages(prev => {
                const filtered = prev.filter(m => !(m.role === 'judge' && m.is_streaming));
                filtered.push({
                  id: Date.now().toString(),
                  role: 'judge',
                  content: data.data.judge_observations,
                  timestamp: newTimestamp,
                  details: { 
                    scores: data.data.judge_scores,
                    questions: data.data.judge_questions,
                    clarifications: data.data.required_clarifications
                  }
                });
                return filtered;
              });
            }
            break;

          case 'final_verdict_completed':
            if (data.data?.final_verdict_details) {
              const v = data.data.final_verdict_details;
              setMessages(prev => {
                const filtered = prev.filter(m => !(m.role === 'judge' && m.is_streaming));
                filtered.push({
                  id: Date.now().toString(),
                  role: 'judge',
                  content: "The court has reached a final verdict.",
                  timestamp: newTimestamp,
                  details: { 
                    verdict: v.verdict,
                    legal_reasoning: v.legal_reasoning,
                    what_turned_the_case: v.what_turned_the_case
                  }
                });
                return filtered;
              });
            }
            break;

          case 'debate_completed':
            setIsDebating(false);
            newMessages.push({
              id: Date.now().toString(),
              role: 'system',
              content: `Trial adjourned.`,
              timestamp: newTimestamp
            });
            eventSource.close();
            break;
            
          case 'error':
            setIsDebating(false);
            newMessages.push({
              id: Date.now().toString(),
              role: 'system',
              content: `ERROR: ${data.message}`,
              timestamp: newTimestamp
            });
            eventSource.close();
            break;
        }
        
        return newMessages;
      });
    };

    eventSource.onerror = () => {
      setIsDebating(false);
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'system',
        content: 'Connection lost.',
        timestamp: new Date()
      }]);
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [caseId]);

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)] max-w-6xl mx-auto bg-gray-50 dark:bg-gray-900 rounded-3xl shadow-2xl overflow-hidden border border-gray-200 dark:border-gray-800">
      
      {/* Header */}
      <div className="bg-white dark:bg-gray-950 px-6 py-4 flex justify-between items-center border-b border-gray-200 dark:border-gray-800 z-10 shadow-sm">
        <div className="flex items-center space-x-4">
          <div className="relative">
            <div className={`w-3 h-3 rounded-full ${isDebating ? 'bg-green-500 animate-pulse' : 'bg-gray-500'}`}></div>
            {isDebating && <div className="absolute top-0 left-0 w-3 h-3 rounded-full bg-green-500 animate-ping opacity-75"></div>}
          </div>
          <h2 className="text-lg font-bold text-gray-800 dark:text-gray-100 uppercase tracking-widest">
            {isDebating ? 'Trial in Session' : 'Trial Concluded'}
          </h2>
        </div>
        <button 
          onClick={onReset}
          className="text-sm px-4 py-2 bg-gray-100 hover:bg-gray-200 dark:bg-gray-800 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg transition-colors font-medium"
        >
          New Case
        </button>
      </div>

      {/* Messages Area */}
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-6 scroll-smooth bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-950"
      >
        <div className="space-y-2">
          {messages.map(msg => (
            <MessageBubble key={msg.id} message={msg} />
          ))}
        </div>
        
        {isDebating && (
          <div className="flex justify-center mt-8 mb-4">
            <div className="flex space-x-2 items-center bg-white/50 dark:bg-gray-800/50 px-4 py-2 rounded-full shadow-sm backdrop-blur-sm border border-gray-200 dark:border-gray-700">
              <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce"></div>
              <div className="w-2 h-2 bg-emerald-500 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
              <div className="w-2 h-2 bg-purple-500 rounded-full animate-bounce" style={{animationDelay: '0.4s'}}></div>
              <span className="text-xs text-gray-500 dark:text-gray-400 font-medium ml-2">Agents are reasoning...</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

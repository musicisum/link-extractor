"use client";

import React, { useState, useRef } from 'react';
import { Search, Globe, Link as LinkIcon, Image as ImageIcon, FileCode, FileText, Download, Play, Loader2, CheckCircle2, AlertCircle, ExternalLink, Zap, Shield, BarChart3, Trash2, Share2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { getCrawlStream } from '@/lib/api';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

type LinkData = {
  url: string;
  type: string;
  text?: string;
  parent_url: string;
  extension?: string;
  is_secure: boolean;
};

type CrawlProgress = {
  total_pages_crawled: number;
  total_links_found: number;
  current_url: string | null;
  status: 'pending' | 'running' | 'completed' | 'failed';
  links?: LinkData[];
  error?: string;
};

export default function Dashboard() {
  const [url, setUrl] = useState('');
  const [depth, setDepth] = useState(1);
  const [progress, setProgress] = useState<CrawlProgress | null>(null);
  const [links, setLinks] = useState<LinkData[]>([]);
  const [filter, setFilter] = useState<string>('all');
  const [isCrawling, setIsCrawling] = useState(false);

  const handleStartCrawl = async () => {
    if (!url) return;
    setIsCrawling(true);
    setLinks([]);
    setProgress({ total_pages_crawled: 0, total_links_found: 0, current_url: null, status: 'pending' });

    try {
      const response = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/crawl`, {
        url,
        max_depth: depth,
        max_pages: 100,
        respect_robots: false
      });
      const { crawl_id } = response.data;
      
      getCrawlStream(crawl_id, (data) => {
        setProgress(data);
        if (data.links) setLinks(data.links);
        if (data.status === 'completed' || data.status === 'failed') setIsCrawling(false);
      }, (err) => {
        setIsCrawling(false);
        setProgress(prev => prev ? { ...prev, status: 'failed', error: 'Connection lost' } : null);
      });
    } catch (err: any) {
      setIsCrawling(false);
      setProgress({ total_pages_crawled: 0, total_links_found: 0, current_url: null, status: 'failed', error: err.response?.data?.detail || 'Failed to start' });
    }
  };

  const filteredLinks = links.filter(link => {
    if (filter === 'all') return true;
    if (filter === 'social') return link.type === 'social';
    if (filter === 'images') return link.type === 'image';
    if (filter === 'docs') return link.type === 'document';
    return link.type === filter;
  });

  return (
    <div className="min-h-screen relative p-4 md:p-8">
      <div className="glow-bg" />
      
      <main className="max-w-6xl mx-auto space-y-6">
        {/* Simplified Header/Input */}
        <div className="glass-card p-6 flex flex-col md:flex-row gap-4 items-center">
          <div className="flex items-center gap-3 pr-6 border-r border-white/10 hidden md:flex">
            <div className="w-10 h-10 bg-[#ff5c00] rounded-xl flex items-center justify-center shadow-[0_0_15px_rgba(255,92,0,0.3)]">
              <LinkIcon className="text-white w-6 h-6" />
            </div>
            <span className="font-bold text-lg">LinkExtractor</span>
          </div>
          
          <div className="flex-1 relative w-full">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 w-5 h-5" />
            <input 
              type="text" 
              placeholder="Paste website URL here..." 
              className="w-full bg-white/5 border border-white/10 rounded-2xl py-4 pl-12 pr-4 focus:ring-2 focus:ring-[#ff5c00]/50 outline-none transition-all text-lg"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={isCrawling}
            />
          </div>

          <div className="flex gap-3 w-full md:w-auto">
            <select 
              className="bg-white/5 border border-white/10 rounded-2xl px-4 py-4 text-sm font-bold outline-none"
              value={depth}
              onChange={(e) => setDepth(Number(e.target.value))}
              disabled={isCrawling}
            >
              {[1, 2, 3].map(d => <option key={d} value={d} className="bg-[#1a1a1a]">Depth {d}</option>)}
            </select>
            
            <button 
              onClick={handleStartCrawl}
              disabled={isCrawling || !url}
              className="flex-1 md:flex-none bg-[#ff5c00] hover:bg-[#ff8a00] disabled:opacity-50 text-white px-8 rounded-2xl font-bold flex items-center justify-center gap-2 transition-all active:scale-95 shadow-lg shadow-orange-500/20 whitespace-nowrap"
            >
              {isCrawling ? <Loader2 className="w-5 h-5 animate-spin" /> : <Play className="w-5 h-5 fill-current" />}
              {isCrawling ? 'Crawling...' : 'Extract Links'}
            </button>
          </div>
        </div>

        {/* Stats Strip */}
        {progress && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="glass-card p-4 flex items-center gap-4">
              <BarChart3 className="text-[#ff5c00] w-5 h-5" />
              <div>
                <p className="text-[10px] uppercase font-bold text-gray-500">Links Found</p>
                <p className="text-xl font-bold">{progress.total_links_found}</p>
              </div>
            </div>
            <div className="glass-card p-4 flex items-center gap-4">
              <Shield className="text-[#ff5c00] w-5 h-5" />
              <div>
                <p className="text-[10px] uppercase font-bold text-gray-500">Status</p>
                <p className="text-sm font-bold uppercase">{progress.status}</p>
              </div>
            </div>
            {progress.current_url && (
              <div className="glass-card p-4 md:col-span-2 flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-[#ff5c00] animate-pulse shrink-0" />
                <p className="text-xs text-gray-400 truncate">{progress.current_url}</p>
              </div>
            )}
          </motion.div>
        )}

        {/* Results Section */}
        <div className="glass-card overflow-hidden">
          <div className="p-4 border-b border-white/10 flex justify-between items-center bg-white/[0.01]">
            <div className="flex gap-2">
              {['all', 'internal', 'external', 'social', 'images'].map(f => (
                <button
                  key={f}
                  onClick={() => setFilter(f)}
                  className={cn(
                    "px-4 py-1.5 rounded-full text-xs font-bold capitalize transition-all",
                    filter === f ? "bg-[#ff5c00] text-white" : "hover:bg-white/5 text-gray-500"
                  )}
                >
                  {f}
                </button>
              ))}
            </div>
            <div className="flex gap-2">
              {navigator.share && (
                <button 
                  onClick={() => {
                    navigator.share({
                      title: 'Link Extractor',
                      text: 'Check out this awesome link extractor tool!',
                      url: window.location.href
                    }).catch(console.error);
                  }}
                  className="text-gray-500 hover:text-[#ff5c00] p-2 transition-colors" title="Share App"
                >
                  <Share2 className="w-5 h-5" />
                </button>
              )}
              <button 
                onClick={() => { setLinks([]); setProgress(null); setUrl(''); }}
                className="text-gray-500 hover:text-red-400 p-2 transition-colors" title="Clear Results"
              >
                <Trash2 className="w-5 h-5" />
              </button>
            </div>
          </div>

          <div className="max-h-[600px] overflow-y-auto">
            {filteredLinks.length > 0 ? (
              <table className="w-full text-left">
                <tbody className="divide-y divide-white/5">
                  {filteredLinks.map((link, i) => (
                    <tr key={i} className="hover:bg-white/[0.02] group">
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          {link.is_secure ? <CheckCircle2 className="w-3 h-3 text-green-500" /> : <AlertCircle className="w-3 h-3 text-amber-500" />}
                          <div className="text-sm font-medium text-blue-400 truncate max-w-xl group-hover:text-[#ff5c00] transition-colors cursor-pointer" onClick={() => window.open(link.url, '_blank')}>
                            {link.url}
                          </div>
                        </div>
                        <div className="text-[10px] text-gray-600 mt-1 ml-6 uppercase font-bold tracking-tight">
                          {link.type} • {link.text || 'No Label'}
                        </div>
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button onClick={() => window.open(link.url, '_blank')} className="p-2 hover:bg-white/10 rounded-lg text-gray-500 hover:text-white">
                          <ExternalLink className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="py-32 text-center text-gray-500">
                {progress?.status === 'completed' ? 'No links found matching filter.' : 'Enter a URL to start extraction.'}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

import React from 'react';
import { Activity, Target, Zap } from 'lucide-react';

export default function About() {
  return (
    <div className="min-h-[calc(100vh-80px)] bg-slate-50 flex items-center justify-center p-6 sm:p-12">
      <div className="max-w-7xl mx-auto w-full grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-20 items-center">
        
        {/* LEFT COLUMN - Text */}
        <div className="order-2 lg:order-1">
          <div className="inline-block px-4 py-1.5 rounded-full bg-blue-100 text-blue-700 font-bold text-xs uppercase tracking-widest mb-6">
            Technology Behind The System
          </div>
          
          <h2 className="text-4xl sm:text-5xl font-black text-slate-900 mb-6 leading-tight">
            About Us
          </h2>
          
          <div className="w-20 h-1.5 bg-blue-600 rounded-full mb-8"></div>
          
          <p className="text-lg text-slate-600 mb-6 leading-relaxed font-light">
            Our Accident Detection and Alert System leverages the power of Artificial Intelligence and the state-of-the-art YOLO (You Only Look Once) model to provide real-time, highly accurate traffic monitoring. By continuously analyzing live video feeds, the system is designed to instantly identify collisions and anomalies on the road.
          </p>
          
          <p className="text-lg text-slate-600 mb-10 leading-relaxed font-light">
            When an incident occurs, our intelligent pipeline validates the event and triggers immediate alerts to emergency services and stakeholders, minimizing response times and ultimately saving lives.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
            <div className="glass-card p-6 border-slate-200 bg-white">
              <Zap className="w-8 h-8 text-blue-600 mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">Real-Time</h3>
              <p className="text-sm text-slate-500">Latency-free video frame analysis.</p>
            </div>
            
            <div className="glass-card p-6 border-slate-200 bg-white">
              <Target className="w-8 h-8 text-blue-600 mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">High Accuracy</h3>
              <p className="text-sm text-slate-500">Powered by YOLO detection models.</p>
            </div>

            <div className="glass-card p-6 border-slate-200 bg-white">
              <Activity className="w-8 h-8 text-blue-600 mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">Instant Alerts</h3>
              <p className="text-sm text-slate-500">Automated notifications and triggers.</p>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN - Image */}
        <div className="order-1 lg:order-2 relative perspective-1000">
          <div className="absolute inset-0 bg-blue-600 rounded-3xl transform rotate-3 scale-105 opacity-10"></div>
          <div className="absolute inset-0 bg-blue-600 rounded-3xl transform -rotate-3 scale-105 opacity-10"></div>
          <div className="relative glass-card overflow-hidden rounded-3xl shadow-2xl shadow-blue-500/20 border border-white">
            <img 
              src="/about-traffic.png" 
              alt="Traffic AI Detection System" 
              className="w-full h-auto object-cover transform hover:scale-105 transition-transform duration-700"
            />
            
            {/* Visual HUD element */}
            <div className="absolute top-6 right-6 bg-white/90 backdrop-blur-sm px-4 py-2 rounded-xl shadow-lg flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
              <span className="text-xs font-black text-slate-800 uppercase tracking-widest">System Active</span>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

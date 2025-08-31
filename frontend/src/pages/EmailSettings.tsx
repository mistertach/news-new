import React, { useState } from 'react';
import Layout from '../components/layout/Layout';
import api from '../services/api';
import { EmailPreviewRequest, FilterParams } from '../types';

const EmailSettings: React.FC = () => {
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [emailParams, setEmailParams] = useState<EmailPreviewRequest>({
    days: 2,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
  });
  const [previewHtml, setPreviewHtml] = useState<string | null>(null);
  const [isSending, setIsSending] = useState<boolean>(false);

  // Handle form input changes
  const handleChange = (e: React.ChangeEvent<HTMLSelectElement | HTMLInputElement>) => {
    const { name, value } = e.target;
    setEmailParams(prev => ({
      ...prev,
      [name]: name === 'days' ? parseInt(value) : value
    }));
  };

  // Preview email
  const handlePreviewEmail = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await api.previewEmail(emailParams);
      setPreviewHtml(response.html);
    } catch (err: any) {
      setError(`Failed to generate email preview: ${err.response?.data?.error || err.message}`);
      setPreviewHtml(null);
    } finally {
      setLoading(false);
    }
  };

  // Send email
  const handleSendEmail = async () => {
    if (!window.confirm('Are you sure you want to send this email?')) {
      return;
    }
    
    setIsSending(true);
    setError(null);
    
    try {
      const response = await api.sendEmail(emailParams as FilterParams);
      setSuccess('Email sent successfully!');
      
      // Clear success message after 5 seconds
      setTimeout(() => setSuccess(null), 5000);
    } catch (err: any) {
      setError(`Failed to send email: ${err.response?.data || err.message}`);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <Layout>
      <div className="mb-6">
        <h1 className="text-3xl font-bold mb-2">Email Settings</h1>
        <p className="text-gray-600">
          Preview and send email digests with categorized news.
        </p>
      </div>
      
      {/* Error message */}
      {error && (
        <div className="mb-4 bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}
      
      {/* Success message */}
      {success && (
        <div className="mb-4 bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded">
          {success}
        </div>
      )}
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Email Parameters */}
        <div className="md:col-span-1 border rounded-lg shadow-sm p-4 bg-white">
          <h2 className="text-lg font-semibold mb-4">Email Parameters</h2>
          
          <div className="mb-4">
            <label htmlFor="days" className="block text-sm font-medium text-gray-700 mb-1">
              Days of News
            </label>
            <select
              id="days"
              name="days"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm"
              value={emailParams.days}
              onChange={handleChange}
            >
              <option value="1">Last 24 hours</option>
              <option value="2">Last 2 days</option>
              <option value="7">Last week</option>
              <option value="30">Last month</option>
            </select>
          </div>
          
          <div className="mb-6">
            <label htmlFor="timezone" className="block text-sm font-medium text-gray-700 mb-1">
              Timezone
            </label>
            <input
              type="text"
              id="timezone"
              name="timezone"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm"
              value={emailParams.timezone}
              onChange={handleChange}
            />
          </div>
          
          <div className="flex flex-col space-y-3">
            <button
              className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:bg-blue-300"
              onClick={handlePreviewEmail}
              disabled={loading}
            >
              {loading ? 'Generating Preview...' : 'Preview Email'}
            </button>
            
            <button
              className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:bg-green-400"
              onClick={handleSendEmail}
              disabled={isSending || !previewHtml}
            >
              {isSending ? 'Sending...' : 'Send Email Now'}
            </button>
          </div>
          
          <div className="mt-4 text-sm text-gray-500">
            <p>
              Note: Email will be sent to the recipients configured in the <code>.env</code> file.
            </p>
          </div>
        </div>
        
        {/* Email Preview */}
        <div className="md:col-span-2 border rounded-lg shadow-sm p-4 bg-white">
          <h2 className="text-lg font-semibold mb-4">Email Preview</h2>
          
          {loading ? (
            <div className="flex justify-center items-center h-64">
              <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            </div>
          ) : previewHtml ? (
            <div className="border rounded-lg overflow-hidden">
              <div className="bg-gray-100 px-4 py-2 flex items-center justify-between border-b">
                <span className="font-medium">Email Preview</span>
              </div>
              <iframe
                title="Email Preview"
                srcDoc={previewHtml}
                className="w-full h-[600px] bg-white"
                sandbox="allow-same-origin"
              />
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-gray-500">
              <p>Click "Preview Email" to generate the email preview</p>
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
};

export default EmailSettings;

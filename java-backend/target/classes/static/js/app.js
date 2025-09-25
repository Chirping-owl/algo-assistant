// ===== 新增：文件上传（优化版）=====
async function uploadFiles() {
  const fileInput = $('file-upload');
  const files = fileInput.files;
  
  if (files.length === 0) {
    alert('请选择要上传的文件');
    return;
  }
  
  // 显示上传中状态
  const uploadBtn = $('upload-btn');
  const originalText = uploadBtn.textContent;
  uploadBtn.disabled = true;
  uploadBtn.textContent = '上传中...';
  
  const formData = new FormData();
  
  // 添加会话ID
  if (state.currentId) {
    formData.append('conversation_id', state.currentId);
  }
  
  // 添加文件
  for (let file of files) {
    formData.append('files', file);
  }
  
  try {
    const res = await fetch(FILES_API, {
      method: 'POST',
      headers: {
        'X-Request-ID': uuid() // 添加请求ID
      },
      body: formData
    });
    
    const result = await res.json();
    
    if (res.ok && result.files) {
      // 添加到已上传文件列表
      result.files.forEach(file => {
        sessionFiles.push({
          id: file.session_file_id || file.id,
          name: file.filename || file.name,
          path: file.path,
          size: file.size || 0
        });
      });
      
      fileInput.value = ''; // 清空文件输入
      save();
      renderUploadedFiles();
      alert(`成功上传 ${result.files.length} 个文件`);
    } else {
      alert('上传失败：' + (result.error || result.message || '未知错误'));
    }
  } catch (e) {
    console.error('上传错误:', e);
    alert('上传失败：' + e.message);
  } finally {
    // 恢复按钮状态
    uploadBtn.disabled = false;
    uploadBtn.textContent = originalText;
  }
}

// ===== RAG 控制按钮事件优化 =====
$('btn-rag-refresh').addEventListener('click', async () => {
  const btn = $('btn-rag-refresh');
  const originalText = btn.textContent;
  
  btn.disabled = true;
  btn.textContent = '刷新中...';
  
  try {
    const res = await fetch('/api/rag/refresh', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Request-ID': uuid()
      }
    });
    
    const result = await res.json();
    
    if (res.ok) {
      alert('知识库刷新成功');
    } else {
      alert('刷新失败：' + (result.error || result.message || '未知错误'));
    }
  } catch (e) {
    console.error('刷新知识库错误:', e);
    alert('刷新失败：' + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
});

$('btn-rag-addpdf').addEventListener('click', () => {
  // 触发文件选择，并自动上传
  const fileInput = $('file-upload');
  fileInput.accept = '.pdf'; // 限制只选择PDF文件
  fileInput.click();
  
  // 监听文件选择
  fileInput.onchange = async () => {
    if (fileInput.files.length > 0) {
      await uploadFiles();
    }
    fileInput.accept = ''; // 重置文件类型限制
  };
});

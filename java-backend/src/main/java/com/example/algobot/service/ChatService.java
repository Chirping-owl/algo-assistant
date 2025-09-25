package com.example.algobot.service;

import com.example.algobot.client.FastApiClient;
import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

@Service
public class ChatService {
    private final FastApiClient client;

    public ChatService(FastApiClient client) {
        this.client = client;
    }

    public ChatResponse ask(ChatRequest req, String requestId) {
        // 将 enable_web_search 也传递给 extra.enable_search
        if (req.getExtra() != null) {
            req.getExtra().setEnable_search(req.isEnable_web_search());
        }
        
        long t0 = System.currentTimeMillis();
        ResponseEntity<ChatResponse> resp = client.postChat(req, requestId);
        ChatResponse body = resp.getBody();
        
        if (body != null && body.getMeta() != null) {
            int gw = (int) (System.currentTimeMillis() - t0);
            body.getMeta().setGateway_latency_ms(gw);
        }
        
        return body;
    }

    public ResponseEntity<Map<String, Object>> uploadFiles(MultipartFile[] files, String conversationId, String requestId) {
        return client.uploadFiles(files, conversationId, requestId);
    }

    public ResponseEntity<Map<String, Object>> refreshRag(String requestId) {
        return client.refreshRag(requestId);
    }

    public ResponseEntity<Map<String, Object>> addPdfToRag(Map<String, Object> request, String requestId) {
        return client.addPdfToRag(request, requestId);
    }
}

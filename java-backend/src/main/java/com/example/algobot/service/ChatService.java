package com.example.algobot.service;

import com.example.algobot.client.FastApiClient;
import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;

@Service
public class ChatService {
    private final FastApiClient client;

    public ChatService(FastApiClient client) {
        this.client = client;
    }

    public ChatResponse ask(ChatRequest req, String requestId) {
        long t0 = System.currentTimeMillis();
        ResponseEntity<ChatResponse> resp = client.postChat(req, requestId);
        ChatResponse body = resp.getBody();
        if (body != null && body.getMeta() != null) {
            int gw = (int) (System.currentTimeMillis() - t0);
            body.getMeta().setGateway_latency_ms(gw);
        }
        return body;
    }
}

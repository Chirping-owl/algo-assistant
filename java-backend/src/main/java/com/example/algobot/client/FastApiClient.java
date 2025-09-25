package com.example.algobot.client;

import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

@Component
public class FastApiClient {

    private final RestTemplate restTemplate;
    private final String baseUrl;

    public FastApiClient(RestTemplate restTemplate, @Value("${fastapi.base-url:http://localhost:8000}") String baseUrl) {
        this.restTemplate = restTemplate;
        this.baseUrl = baseUrl;
    }

    public ResponseEntity<ChatResponse> postChat(ChatRequest req, String requestId) {
        String url = baseUrl + "/chat";
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set("X-Request-ID", requestId);
        HttpEntity<ChatRequest> entity = new HttpEntity<>(req, headers);
        return restTemplate.exchange(url, HttpMethod.POST, entity, ChatResponse.class);
    }
}

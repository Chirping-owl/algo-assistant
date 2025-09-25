package com.example.algobot.client;

import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.*;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.Map;

@Component
public class FastApiClient {

    private final RestTemplate restTemplate;
    private final String baseUrl;

    public FastApiClient(RestTemplate restTemplate, @Value("${fastapi.base-url:http://localhost:8000}") String baseUrl) {
        this.restTemplate = restTemplate;
        this.baseUrl = baseUrl;
    }

    /**
     * 发送聊天请求到 Python FastAPI
     */
    public ResponseEntity<ChatResponse> postChat(ChatRequest req, String requestId) {
        String url = baseUrl + "/chat";
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set("X-Request-ID", requestId);
        HttpEntity<ChatRequest> entity = new HttpEntity<>(req, headers);

        return restTemplate.exchange(url, HttpMethod.POST, entity, ChatResponse.class);
    }

    /**
     * 上传文件到 Python FastAPI
     */
    public ResponseEntity<Map<String, Object>> uploadFiles(MultipartFile[] files, String conversationId, String requestId) {
        String url = baseUrl + "/files";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);
        headers.set("X-Request-ID", requestId);

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        // 添加会话ID（如果有）
        if (conversationId != null && !conversationId.isEmpty()) {
            body.add("conversation_id", conversationId);
        }

        // 添加文件
        for (MultipartFile file : files) {
            try {
                ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
                    @Override
                    public String getFilename() {
                        return file.getOriginalFilename();
                    }
                };
                body.add("files", resource);
            } catch (IOException e) {
                throw new RuntimeException("文件读取失败: " + file.getOriginalFilename(), e);
            }
        }

        HttpEntity<MultiValueMap<String, Object>> entity = new HttpEntity<>(body, headers);

        // ✅ 使用 ParameterizedTypeReference 解决泛型擦除问题
        return restTemplate.exchange(
                url,
                HttpMethod.POST,
                entity,
                new ParameterizedTypeReference<Map<String, Object>>() {}
        );
    }

    /**
     * 刷新知识库
     */
    public ResponseEntity<Map<String, Object>> refreshRag(String requestId) {
        String url = baseUrl + "/rag/refresh";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set("X-Request-ID", requestId);

        HttpEntity<String> entity = new HttpEntity<>("{}", headers);

        // ✅ 使用 ParameterizedTypeReference 解决泛型擦除问题
        return restTemplate.exchange(
                url,
                HttpMethod.POST,
                entity,
                new ParameterizedTypeReference<Map<String, Object>>() {}
        );
    }

    /**
     * 添加PDF到知识库
     */
    public ResponseEntity<Map<String, Object>> addPdfToRag(Map<String, Object> request, String requestId) {
        String url = baseUrl + "/rag/addpdf";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set("X-Request-ID", requestId);

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(request, headers);

        // ✅ 使用 ParameterizedTypeReference 解决泛型擦除问题
        return restTemplate.exchange(
                url,
                HttpMethod.POST,
                entity,
                new ParameterizedTypeReference<Map<String, Object>>() {}
        );
    }

    /**
     * 通用的GET请求方法 (可选)
     */
    public ResponseEntity<Map<String, Object>> getRequest(String endpoint, String requestId) {
        String url = baseUrl + endpoint;

        HttpHeaders headers = new HttpHeaders();
        headers.set("X-Request-ID", requestId);

        HttpEntity<String> entity = new HttpEntity<>(headers);

        return restTemplate.exchange(
                url,
                HttpMethod.GET,
                entity,
                new ParameterizedTypeReference<Map<String, Object>>() {}
        );
    }

    /**
     * 通用的POST请求方法 (可选)
     */
    public ResponseEntity<Map<String, Object>> postRequest(String endpoint, Object requestBody, String requestId) {
        String url = baseUrl + endpoint;

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set("X-Request-ID", requestId);

        HttpEntity<Object> entity = new HttpEntity<>(requestBody, headers);

        return restTemplate.exchange(
                url,
                HttpMethod.POST,
                entity,
                new ParameterizedTypeReference<Map<String, Object>>() {}
        );
    }
}

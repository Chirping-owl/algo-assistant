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
import java.nio.charset.StandardCharsets;
import java.util.Map;

@Component
public class FastApiClient {

    private final RestTemplate restTemplate;
    private final String baseUrl;

    public FastApiClient(RestTemplate restTemplate,
                         @Value("${fastapi.base-url:http://localhost:8000}") String baseUrl) {
        this.restTemplate = restTemplate;
        this.baseUrl = baseUrl;
    }

    /** 聊天 */
    public ResponseEntity<ChatResponse> postChat(ChatRequest req, String requestId) {
        String url = baseUrl + "/chat";
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        if (requestId != null) headers.set("X-Request-ID", requestId);

        HttpEntity<ChatRequest> entity = new HttpEntity<>(req, headers);
        return restTemplate.exchange(url, HttpMethod.POST, entity, ChatResponse.class);
    }

    /** 上传文件到 Python FastAPI
     *
     * 注意：
     * 1) 确认 Python 端的路由与字段名：
     *    - 如果后端是 @Post("/files/upload") 且接收字段名为 "file"（单文件），改为 url=/files/upload 且 body.add("file", resource)
     *    - 如果后端接收多文件字段名 "files"，保持本实现（body.add("files", ... ) 可多次添加）
     */
    public ResponseEntity<Map<String, Object>> uploadFiles(MultipartFile[] files,
                                                           String conversationId,
                                                           String requestId) {
        // 如你的后端是 /files/upload，请改这里
        String url = baseUrl + "/files";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);
        if (requestId != null) headers.set("X-Request-ID", requestId);

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        if (conversationId != null && !conversationId.isEmpty()) {
            body.add("conversation_id", conversationId);
        }

        // 多文件：每个文件作为一个"files"表单项
        for (MultipartFile file : files) {
            body.add("files", buildFilePart(file));
        }

        HttpEntity<MultiValueMap<String, Object>> entity = new HttpEntity<>(body, headers);

        // 使用 ParameterizedTypeReference 解决泛型擦除问题
        ParameterizedTypeReference<Map<String, Object>> typeRef =
                new ParameterizedTypeReference<Map<String, Object>>() {};
        return restTemplate.exchange(url, HttpMethod.POST, entity, typeRef);
    }

    /** 刷新知识库 */
    public ResponseEntity<Map<String, Object>> refreshRag(String requestId) {
        String url = baseUrl + "/rag/refresh";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        if (requestId != null) headers.set("X-Request-ID", requestId);

        HttpEntity<String> entity = new HttpEntity<>("{}", headers);

        ParameterizedTypeReference<Map<String, Object>> typeRef =
                new ParameterizedTypeReference<Map<String, Object>>() {};
        return restTemplate.exchange(url, HttpMethod.POST, entity, typeRef);
    }

    /** 添加 PDF 到知识库 */
    public ResponseEntity<Map<String, Object>> addPdfToRag(Map<String, Object> request, String requestId) {
        String url = baseUrl + "/rag/addpdf";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        if (requestId != null) headers.set("X-Request-ID", requestId);

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(request, headers);

        ParameterizedTypeReference<Map<String, Object>> typeRef =
                new ParameterizedTypeReference<Map<String, Object>>() {};
        return restTemplate.exchange(url, HttpMethod.POST, entity, typeRef);
    }

    /** 将 MultipartFile 包装成带文件名的 ByteArrayResource，并设置 Content-Disposition */
    private HttpEntity<ByteArrayResource> buildFilePart(MultipartFile file) {
        try {
            ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
                @Override
                public String getFilename() {
                    return file.getOriginalFilename();
                }
            };

            HttpHeaders partHeaders = new HttpHeaders();
            // 按后端的字段名来，这里构建单个 part，不设置 name；name 由 body.add("files", ...) 指定
            ContentDisposition cd = ContentDisposition.builder("form-data")
                    .name("files")
                    .filename(file.getOriginalFilename(), StandardCharsets.UTF_8)
                    .build();
            partHeaders.setContentDisposition(cd);
            // 让后端自己判别也可不设；若要严格，可根据扩展名推断
            partHeaders.setContentType(MediaType.APPLICATION_OCTET_STREAM);

            return new HttpEntity<>(resource, partHeaders);
        } catch (IOException e) {
            throw new RuntimeException("文件读取失败: " + file.getOriginalFilename(), e);
        }
    }
}

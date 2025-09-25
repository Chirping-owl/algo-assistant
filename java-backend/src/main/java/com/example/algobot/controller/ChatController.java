package com.example.algobot.controller;

import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import com.example.algobot.service.ChatService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class ChatController {

    private final ChatService service;

    public ChatController(ChatService service) {
        this.service = service;
    }

    @PostMapping(value = "/ask", consumes = {"application/json", "application/x-www-form-urlencoded"})
    public ChatResponse ask(@Valid @RequestBody ChatRequest req, HttpServletRequest httpReq) {
        String rid = httpReq.getHeader("X-Request-ID");
        if (rid == null || rid.isEmpty()) rid = java.util.UUID.randomUUID().toString();
        return service.ask(req, rid);
    }

    /**
     * 文件上传接口 - 转发到 Python FastAPI
     */
    @PostMapping("/files")
    public ResponseEntity<Map<String, Object>> uploadFiles(
            @RequestParam("files") MultipartFile[] files,
            @RequestParam(value = "conversation_id", required = false) String conversationId,
            HttpServletRequest httpReq) {
        
        String rid = httpReq.getHeader("X-Request-ID");
        if (rid == null || rid.isEmpty()) rid = java.util.UUID.randomUUID().toString();
        
        return service.uploadFiles(files, conversationId, rid);
    }

    /**
     * 刷新知识库接口
     */
    @PostMapping("/rag/refresh")
    public ResponseEntity<Map<String, Object>> refreshRag(HttpServletRequest httpReq) {
        String rid = httpReq.getHeader("X-Request-ID");
        if (rid == null || rid.isEmpty()) rid = java.util.UUID.randomUUID().toString();
        
        return service.refreshRag(rid);
    }

    /**
     * 添加PDF到知识库
     */
    @PostMapping("/rag/addpdf")
    public ResponseEntity<Map<String, Object>> addPdfToRag(
            @RequestBody Map<String, Object> request,
            HttpServletRequest httpReq) {
        
        String rid = httpReq.getHeader("X-Request-ID");
        if (rid == null || rid.isEmpty()) rid = java.util.UUID.randomUUID().toString();
        
        return service.addPdfToRag(request, rid);
    }
}

package com.example.algobot.controller;

import com.example.algobot.dto.request.ChatRequest;
import com.example.algobot.dto.response.ChatResponse;
import com.example.algobot.service.ChatService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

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
}

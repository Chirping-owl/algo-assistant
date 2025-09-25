package com.example.algobot.exception;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ExceptionHandler;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

@ControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> handleValidation(MethodArgumentNotValidException ex) {
        Map<String, Object> err = new HashMap<>();
        Map<String, Object> detail = new HashMap<>();
        detail.put("code", ErrorCodes.BAD_REQUEST.name());
        detail.put("message", ex.getMessage());
        detail.put("trace_id", UUID.randomUUID().toString());
        err.put("error", detail);
        return new ResponseEntity<>(err, HttpStatus.BAD_REQUEST);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, Object>> handleGeneral(Exception ex) {
        Map<String, Object> err = new HashMap<>();
        Map<String, Object> detail = new HashMap<>();
        detail.put("code", ErrorCodes.INTERNAL.name());
        detail.put("message", ex.getMessage());
        detail.put("trace_id", UUID.randomUUID().toString());
        err.put("error", detail);
        return new ResponseEntity<>(err, HttpStatus.INTERNAL_SERVER_ERROR);
    }
}

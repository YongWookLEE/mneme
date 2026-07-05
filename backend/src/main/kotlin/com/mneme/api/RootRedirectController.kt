package com.mneme.api

import org.springframework.beans.factory.annotation.Value
import org.springframework.http.HttpStatus
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController
import java.net.URI

/**
 * 백엔드 포트(8080) 루트 접속을 프론트 오리진으로 리다이렉트.
 *
 * 사용자가 실수로 http://localhost:8080/에 브라우저로 접속하면 프론트가 없어 whitelabel error가 뜬다.
 * OAuth 세션 쿠키·SPA 진입점 오리진을 통일하기 위해 Caddy 앞단 오리진(`MNEME_BASE_URL`)으로 302 리다이렉트한다.
 */
@RestController
class RootRedirectController(
    @Value("\${mneme.base-url}") private val baseUrl: String,
) {
    /**
     * GET / 루트 접속을 프론트 오리진 루트로 유도.
     */
    @GetMapping("/")
    fun redirectToFrontend(): ResponseEntity<Void> =
        ResponseEntity
            .status(HttpStatus.FOUND)
            .location(URI.create("$baseUrl/"))
            .build()
}

<?php
declare(strict_types=1);

function validate_registration(array $in): array
{
    $errors = [];
    $name = trim((string)($in['name'] ?? ''));
    $len = preg_match_all('/./su', $name);  // mbstring is not enabled in every PHP install
    if (!isset($in['name']) || $len < 2 || $len > 50) {
        $errors['name'] = 'Name must be 2-50 characters.';
    }
    $email = trim((string)($in['email'] ?? ''));
    if (!isset($in['email']) || filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
        $errors['email'] = 'E-mail is not valid.';
    }
    $ageRaw = $in['age'] ?? null;
    $age = is_int($ageRaw) ? $ageRaw : (is_string($ageRaw) && preg_match('/^\d+$/', trim($ageRaw)) ? (int)trim($ageRaw) : null);
    if ($age === null || $age < 13 || $age > 120) {
        $errors['age'] = 'Age must be a whole number from 13 to 120.';
    }
    $pw = (string)($in['password'] ?? '');
    if (strlen($pw) < 8 || !preg_match('/\pL/u', $pw) || !preg_match('/\d/', $pw)) {
        $errors['password'] = 'Password needs 8+ characters with a letter and a digit.';
    }
    if (!isset($in['password_confirm']) || (string)$in['password_confirm'] !== $pw) {
        $errors['password_confirm'] = 'Passwords do not match.';
    }
    if ($errors) {
        return ['ok' => false, 'errors' => $errors, 'data' => []];
    }
    return ['ok' => true, 'errors' => [], 'data' => ['name' => $name, 'email' => strtolower($email), 'age' => $age]];
}

if (PHP_SAPI !== 'cli' && realpath($_SERVER['SCRIPT_FILENAME'] ?? '') === __FILE__) {
    header('Content-Type: application/json; charset=utf-8');
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
        http_response_code(405);
        echo json_encode(['ok' => false, 'error' => 'POST only']);
        exit;
    }
    $res = validate_registration($_POST);
    http_response_code($res['ok'] ? 200 : 422);
    echo json_encode($res['ok'] ? ['ok' => true, 'data' => $res['data']] : ['ok' => false, 'errors' => $res['errors']]);
}

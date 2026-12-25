/* ZagrosVP - Fake Site / Fallback Dashboard Page
 * Secure HTML/CSS/JS upload with path traversal protection and atomic swap
 */

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Button, Card, CardHeader, CardBody, Alert, Form, FormGroup, Label, Input, FileReader } from "react-bootstrap";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useToast } from "react-hot-toast";
import { v4 as uuidv4 } from "uuid";

// Types
interface UploadResult {
  status: "success" | "error";
  message: string;
  files_deployed?: number;
  uncompressed_size?: number;
}

// Mock API hook
const useFakeSiteAPI = () => {
  const [files, setFiles] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const uploadArchive = async (file: File) => {
    setLoading(true);
    try {
      // const formData = new FormData();
      // formData.append("file", file);
      // const res = await fetch("/api/fake-site/upload-archive", {
      //   method: "POST",
      //   body: formData,
      //   credentials: "include",
      // });
      // const result: UploadResult = await res.json();
      // if (result.status === "success") {
      //   setFiles((prev) => [...new Set([...prev, ...result.data.files_deployed.map((f: any) => f)])]);
      //   showToast(t("fake_site.uploaded"), "success");
      // }
    } catch (e) {
      setError("Upload failed");
    } finally {
      setLoading(false);
    }
  };

  const uploadSingleFile = async (file: File) => {
    setLoading(true);
    try {
      // const formData = new FormData();
      // formData.append("file", file);
      // const res = await fetch("/api/fake-site/upload-file", {
      //   method: "POST",
      //   body: formData,
      //   credentials: "include",
      // });
      // const result = await res.json();
      // if (result.status === "success") {
      //   setFiles((prev) => [...prev, result.data.filename]);
      //   showToast(t("fake_site.file_uploaded"), "success");
      // }
    } catch (e) {
      setError("Upload failed");
    } finally {
      setLoading(false);
    }
  };

  const removeFile = async (filename: string) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/fake-site/files", {
      //   method: "DELETE",
      //   body: JSON.stringify({ filename }),
      //   headers: { "Content-Type": "application/json" },
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setFiles(prev => prev.filter(f => f !== filename));
      //   showToast(t("fake_site.removed"), "success");
      // }
    } catch (e) {
      setError("Failed to remove file");
    } finally {
      setLoading(false);
    }
  };

  const refreshFiles = async () => {
    setLoading(true);
    try {
      // const res = await fetch("/api/fake-site/files", { credentials: "include" });
      // const data = await res.json();
      // setFiles(data.files || []);
    } catch (e) {
      setError("Failed to refresh file list");
    } finally {
      setLoading(false);
    }
  };

  return { files, loading, error, uploadArchive, uploadSingleFile, removeFile, refreshFiles };
};

// ============================================
// FakeSitePage Component
// ============================================

export const FakeSitePage: React.FC = () => {
  const { t } = useTranslation();
  const { toast } = useToast();
  const navigate = useNavigate();
  const { files, loading, error, uploadArchive, uploadSingleFile, removeFile, refreshFiles } = useFakeSiteAPI();

  return (
    <Container fluid>
      <Row className="mb-4">
        <Col md={8} lg={6}>
          <h1 className="page-title">
            <FontAwesomeIcon icon="folder" className="me-2" />{t("fake_site.title")}
          </h1>
        </Col>
        <Col md={4} lg={6} className="text-end">
          <Button variant="outline-primary" onClick={refreshFiles}>
            {t("general.refresh")}
          </Button>
        </Col>
      </Row>

      {error && <Alert variant="danger">{error}</Alert>}

      {/* Upload Archive Section */}
      <Card mt-3>
        <CardHeader>
          <h5 className="card-title">{t("fake_site.upload_archive")}</h5>
        </CardHeader>
        <CardBody>
          <Form onSubmit={(e) => {
            e.preventDefault();
            const file: File = (e.target as HTMLFormElement).file.files[0];
            if (file) {
              uploadArchive(file);
            } else {
              toast.warning(t("fake_site.select_file"));
            }
          }}>
            <FormGroup controlId="formArchive">
              <Label component={null}>{t("fake_site.select_zip")}</Label>
              <Input type="file" name="file" accept=".zip,.tar" />
              <p className="form-text small text-muted">
                {t("fake_site.zip_limits")}
              </p>
            </FormGroup>
            <Button type="submit" variant="primary">
              {t("fake_site.upload")}
            </Button>
          </Form>
        </CardBody>
      </Card>

      {/* Single File Upload */}
      <Card mt-3>
        <CardHeader>
          <h5 className="card-title">{t("fake_site.upload_file")}</h5>
        </CardHeader>
        <CardBody>
          <Form onSubmit={(e) => {
            e.preventDefault();
            const file: File = (e.target as HTMLFormElement).file.files[0];
            if (file) {
              uploadSingleFile(file);
            } else {
              toast.warning(t("fake_site.select_file"));
            }
          }}>
            <FormGroup controlId="formSingleFile">
              <Label component={null}>{t("fake_site.select_file")}</Label>
              <Input type="file" name="file" accept=".html,.css,.js,.json,.svg,.png,.jpg,.jpeg,.webp,.ico,.txt" />
            </FormGroup>
            <Button type="submit" variant="primary">
              {t("fake_site.upload")}
            </Button>
          </Form>
        </CardBody>
      </Card>

      {/* Deployed Files List */}
      <Card mt-3>
        <CardHeader>
          <h5 className="card-title">
            {t("fake_site.deployed_files", { count: files.length })}
          </h5>
        </CardHeader>
        <CardBody>
          {files.length === 0 ? (
            <p className="text-muted">{t("fake_site.no_files")}</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-hover mb-0">
                <thead>
                  <tr>
                    <th>{t("general.name")}</th>
                    <th>{t("general.size")}</th>
                    <th>{t("general.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {files.map((filename, index) => (
                    <tr key={index}>
                      <td>{filename}</td>
                      <td>
                        <FontAwesomeIcon icon="file" size="xs" className="me-1" />{t("general.calculating")}
                      </td>
                      <td>
                        <Button
                          variant="link"
                          size="sm"
                          onClick={() => removeFile(filename)}
                        >
                          {t("general.remove")}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardBody>
      </Card>
    </Container>
  );
};

// Translations
const fakeSiteTranslations = {
  title: "Fake Site / Fallback",
  upload_archive: "Upload ZIP Archive",
  upload_file: "Upload Single File",
  select_zip: "Select ZIP archive (.html, .css, .js, etc.)",
  select_file: "Select file",
  zip_limits: "Max 10 MB compressed, 30 MB uncompressed. Max 200 files. Only static assets allowed.",
  deployed_files: "Deployed files ({count})",
  no_files: "No files deployed yet.",
  remove: "Remove",
};
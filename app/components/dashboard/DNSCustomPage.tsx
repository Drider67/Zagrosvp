/* ZagrosVP - Custom DNS Dashboard Page
 * DoH (8053), DoT (853), and Smart DNS (5353) with domain rules
 */

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Button, Card, CardHeader, CardBody, Alert, Form, FormGroup, Label, Input, TextArea } from "react-bootstrap";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useToast } from "react-hot-toast";

// Types
interface DNSCustomConfig {
  enable_doh: boolean;
  enable_dot: boolean;
  enable_smart_dns: boolean;
  doh_port: number;
  dot_port: number;
  smart_dns_port: number;
  upstream_dns: string;
  domain_rules: { domain: string; upstream: string }[];
}

// Mock API hook
const useDNSCustomAPI = () => {
  const [config, setConfig] = useState<DNSCustomConfig>({
    enable_doh: true,
    enable_dot: true,
    enable_smart_dns: true,
    doh_port: 8053,
    dot_port: 853,
    smart_dns_port: 5353,
    upstream_dns: "8.8.8.8",
    domain_rules: [],
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const updateConfig = async (newConfig: DNSCustomConfig) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/dns-custom/config", {
      //   method: "PUT",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify(newConfig),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setConfig(newConfig);
      // }
    } catch (e) {
      setError("Failed to update config");
    } finally {
      setLoading(false);
    }
  };

  const addDomainRule = async (domain: string, upstream: string) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/dns-custom/domain-rules", {
      //   method: "POST",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify({ domain, upstream }),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setConfig(prev => ({
      //     ...prev,
      //     domain_rules: [...prev.domain_rules, { domain, upstream }],
      //   }));
      //   showToast(t("dns.custom_rule_added"), "success");
      // }
    } catch (e) {
      setError("Failed to add domain rule");
    } finally {
      setLoading(false);
    }
  };

  const removeDomainRule = async (domain: string) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/dns-custom/domain-rules?domain=" + domain, {
      //   method: "DELETE",
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setConfig(prev => ({
      //     ...prev,
      //     domain_rules: prev.domain_rules.filter(r => r.domain !== domain),
      //   }));
      // }
    } catch (e) {
      setError("Failed to remove domain rule");
    } finally {
      setLoading(false);
    }
  };

  return { config, loading, error, updateConfig, addDomainRule, removeDomainRule };
};

// ============================================
// DNSCustomPage Component
// ============================================

export const DNSCustomPage: React.FC = () => {
  const { t } = useTranslation();
  const { toast } = useToast();
  const navigate = useNavigate();
  const { config, loading, error, updateConfig, addDomainRule, removeDomainRule } = useDNSCustomAPI();

  return (
    <Container fluid>
      <Row className="mb-4">
        <Col md={8} lg={6}>
          <h1 className="page-title">
            <FontAwesomeIcon icon="network-wired" className="me-2" />{t("dns_custom.title")}
          </h1>
        </Col>
        <Col md={4} lg={6} className="text-end">
          <Button variant="outline-primary" onClick={() => updateConfig(config)}>
            {t("general.save")}
          </Button>
        </Col>
      </Row>

      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader>
          <h5 className="card-title">{t("dns_custom.config")}</h5>
        </CardHeader>
        <CardBody>
          <Form onSubmit={(e) => {
            e.preventDefault();
            const formData = new FormData(e.target as HTMLFormElement);
            const newConfig: DNSCustomConfig = {
              enable_doh: formData.get("enable_doh") === "on",
              enable_dot: formData.get("enable_dot") === "on",
              enable_smart_dns: formData.get("enable_smart_dns") === "on",
              doh_port: parseInt(formData.get("doh_port") as string) || 8053,
              dot_port: parseInt(formData.get("dot_port") as string) || 853,
              smart_dns_port: parseInt(formData.get("smart_dns_port") as string) || 5353,
              upstream_dns: formData.get("upstream_dns") as string,
              domain_rules: config.domain_rules,
            };
            updateConfig(newConfig);
          }}>
            <FormGroup controlId="formEnableDOH">
              <Label component={null}>
                <Input type="checkbox" defaultChecked={config.enable_doh} name="enable_doh" />
                {t("dns_custom.enable_doh")}
              </Label>
            </FormGroup>

            <FormGroup controlId="formEnableDOT">
              <Label component={null}>
                <Input type="checkbox" defaultChecked={config.enable_dot} name="enable_dot" />
                {t("dns_custom.enable_dot")}
              </Label>
            </FormGroup>

            <FormGroup controlId="formEnableSmartDNS">
              <Label component={null}>
                <Input type="checkbox" defaultChecked={config.enable_smart_dns} name="enable_smart_dns" />
                {t("dns_custom.enable_smart_dns")}
              </Label>
            </FormGroup>

            {/* Port inputs shown when enabled */}
            {config.enable_doh && (
              <FormGroup controlId="formDOHPort">
                <Label component={null}>{t("dns_custom.doh_port")}</Label>
                <Input type="number" defaultValue={config.doh_port} name="doh_port" />
              </FormGroup>
            )}

            {config.enable_dot && (
              <FormGroup controlId="formDOTPort">
                <Label component={null}>{t("dns_custom.dot_port")}</Label>
                <Input type="number" defaultValue={config.dot_port} name="dot_port" />
              </FormGroup>
            )}

            {config.enable_smart_dns && (
              <FormGroup controlId="formSmartDNSPort">
                <Label component={null}>{t("dns_custom.smart_dns_port")}</Label>
                <Input type="number" defaultValue={config.smart_dns_port} name="smart_dns_port" />
              </FormGroup>
            )}

            <FormGroup controlId="formUpstreamDNS">
              <Label component={null}>{t("dns_custom.upstream_dns")}</Label>
              <Input type="text" defaultValue={config.upstream_dns} name="upstream_dns" />
            </FormGroup>
          </Form>
        </CardBody>
      </Card>

      {/* Domain Rules Management */}
      <Card mt-4>
        <CardHeader>
          <h5 className="card-title">
            {t("dns_custom.domain_rules", { count: config.domain_rules.length })}
          </h5>
        </CardHeader>
        <CardBody>
          {config.domain_rules.length === 0 ? (
            <p className="text-muted">{t("dns_custom.no_rules")}</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-hover mb-0">
                <thead>
                  <tr>
                    <th>{t("general.domain")}</th>
                    <th>{t("dns_custom.upstream")}</th>
                    <th>{t("general.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {config.domain_rules.map((rule, index) => (
                    <tr key={index}>
                      <td>{rule.domain}</td>
                      <td>{rule.upstream}</td>
                      <td>
                        <Button
                          variant="link"
                          size="sm"
                          onClick={() => removeDomainRule(rule.domain)}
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

      {/* Add Domain Rule Form */}
      <Card mt-4>
        <CardHeader>
          <h5 className="card-title">{t("dns_custom.add_rule")}</h5>
        </CardHeader>
        <CardBody>
          <Form>
            <FormGroup controlId="formNewDomain">
              <Label component={null}>{t("dns_custom.new_domain")}</Label>
              <Input type="text" name="new_domain" placeholder="example.com" />
            </FormGroup>
            <FormGroup controlId="formNewUpstream">
              <Label component={null}>{t("dns_custom.new_upstream")}</Label>
              <Input type="text" name="new_upstream" placeholder="8.8.8.8" />
            </FormGroup>
            <Button type="submit" variant="primary">
              {t("dns_custom.add")}
            </Button>
          </Form>
        </CardBody>
      </Card>
    </Container>
  );
};

// Translations
const dnsCustomTranslations = {
  title: "Custom DNS",
  config: "Configuration",
  domain_rules: "Domain Rules ({count})",
  no_rules: "No domain rules configured. Add rules to forward specific domains.",
  enable_doh: "DNS over HTTPS (port 8053)",
  enable_dot: "DNS over TLS (port 853)",
  enable_smart_dns: "Smart DNS (port 5353)",
  add_rule: "Add Rule",
};